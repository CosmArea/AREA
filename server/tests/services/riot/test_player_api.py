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
    monkeypatch.setattr("src.services.riot.player.client_from_env", lambda: riot.client())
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
    monkeypatch.setattr("src.services.riot.player.client_from_env", lambda: riot.client())
    riot.failure = httpx.Response(404)
    headers = await confirmed_user("lol-refused@example.com")

    response = await client.post(
        "/workflows", json={"name": "t", "definition": lol_workflow("Ghost#TAG")}, headers=headers
    )

    assert response.status_code == 400
    assert "does not exist" in response.text
    # the Riot ID itself never appears in the error (personal data)
    assert "Ghost" not in response.text
