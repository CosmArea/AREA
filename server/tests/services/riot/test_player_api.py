"""The LoL save-time resolution, end to end through the workflow API (needs PostgreSQL)."""

from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest
from httpx import AsyncClient
from sqlalchemy import text

from src import security
from src.db import session
from src.db.migrate import apply_migrations
from src.services.riot.player import RiotEvent
from src.workflows.event import WORKFLOW_EVENTS

from .conftest import FakeRiot

pytestmark = pytest.mark.anyio

PUUID = "fake-puuid-for-tests"


class _TestEvent(RiotEvent):
    """A minimal concrete LoL event, to exercise the shared resolution."""

    def poll(self) -> bool:
        return False

    def fetch_content(self) -> Any | None:
        return None


@pytest.fixture(autouse=True)
async def empty_users() -> AsyncIterator[None]:
    async with session.engine.begin() as conn:
        await apply_migrations(conn)
        await conn.execute(text("TRUNCATE users CASCADE"))
    yield


async def confirmed_user(email: str) -> dict[str, str]:
    async with session.engine.begin() as conn:
        result = await conn.execute(
            text(
                "INSERT INTO users (email, password_hash, confirmed_at) "
                "VALUES (:email, 'unused', now()) RETURNING id"
            ),
            {"email": email},
        )
        user_id = result.scalar_one()
    return {"Authorization": f"Bearer {security.create_access_token(user_id)}"}


def lol_workflow(riot_id: str) -> dict[str, Any]:
    return {
        "workflow": {},
        "nodes": [
            {
                "id": "start",
                "type": "control",
                "control": "start",
                "event-type": "riot.test",
                "config": {"riot_id": riot_id, "platform": "euw1"},
                "next": "end",
            },
            {"id": "end", "type": "control", "control": "end"},
        ],
    }


async def test_saving_stores_the_resolved_puuid(
    client: AsyncClient, riot: FakeRiot, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(WORKFLOW_EVENTS, "riot.test", _TestEvent)
    monkeypatch.setattr("src.services.riot.player.shared_client", lambda: riot.client())
    riot.responses = [httpx.Response(200, json={"puuid": PUUID})]
    headers = await confirmed_user("lol-save@example.com")

    response = await client.post(
        "/workflows", json={"name": "t", "definition": lol_workflow("Name#TAG")}, headers=headers
    )

    assert response.status_code == 201
    config = response.json()["definition"]["nodes"][0]["config"]
    assert config["puuid"] == PUUID
    assert config["riot_id"] == "Name#TAG"


async def test_saving_an_unknown_riot_id_is_refused(
    client: AsyncClient, riot: FakeRiot, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(WORKFLOW_EVENTS, "riot.test", _TestEvent)
    monkeypatch.setattr("src.services.riot.player.shared_client", lambda: riot.client())
    riot.failure = httpx.Response(404)
    headers = await confirmed_user("lol-refused@example.com")

    response = await client.post(
        "/workflows", json={"name": "t", "definition": lol_workflow("Ghost#TAG")}, headers=headers
    )

    assert response.status_code == 400
    assert "does not exist" in response.text
    # the Riot ID itself never appears in the error (personal data)
    assert "Ghost" not in response.text


async def test_disabling_a_workflow_works_even_when_riot_is_down(
    client: AsyncClient, riot: FakeRiot, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A toggle or a rename sends the stored definition back: the trigger is unchanged,
    so it must not be resolved again (Riot may be unreachable or the key expired)."""
    monkeypatch.setitem(WORKFLOW_EVENTS, "riot.test", _TestEvent)
    monkeypatch.setattr("src.services.riot.player.shared_client", lambda: riot.client())
    riot.responses = [httpx.Response(200, json={"puuid": PUUID})]
    headers = await confirmed_user("lol-toggle@example.com")

    created = await client.post(
        "/workflows", json={"name": "t", "definition": lol_workflow("Name#TAG")}, headers=headers
    )
    assert created.status_code == 201
    body = created.json()
    calls_after_save = len(riot.requests)

    riot.failure = httpx.ConnectError("down")  # Riot does not answer any more
    riot.responses = []
    response = await client.put(
        f"/workflows/{body['id']}",
        json={"name": "renamed", "enabled": False, "definition": body["definition"]},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["enabled"] is False
    assert response.json()["name"] == "renamed"
    assert len(riot.requests) == calls_after_save  # Riot was not called again
