"""POST /mobile/workflows/{id}/press: the mobile app's Run button, up to the recorded run."""

import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import text

from src import security
from src.db import session
from src.db.migrate import apply_migrations
from src.runner import Runner

pytestmark = pytest.mark.anyio


def awkfl(trigger: str = "area_mobile.button_pressed") -> dict[str, Any]:
    start: dict[str, Any] = {"id": "start", "type": "control", "control": "start", "next": "log"}
    start["event-type"] = trigger
    if trigger == "builtin.time.interval_elapsed":
        start["config"] = {"interval_sec": 60}
    return {
        "workflow": {},
        "nodes": [
            start,
            {
                "id": "log",
                "type": "reaction",
                "reaction-type": "builtin.logs.new_message",
                "next": "end",
            },
            {"id": "end", "type": "control", "control": "end"},
        ],
    }


async def confirmed_user(email: str) -> dict[str, str]:
    """Creates a confirmed user and returns the headers that authenticate as them."""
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


@pytest.fixture(autouse=True)
async def empty_users() -> AsyncIterator[None]:
    async with session.engine.begin() as conn:
        await apply_migrations(conn)
        await conn.execute(text("TRUNCATE users CASCADE"))
    yield


async def save(
    client: AsyncClient, user: dict[str, str], definition: dict[str, Any], enabled: bool = True
) -> str:
    body = {"name": "Run from my phone", "enabled": enabled, "definition": definition}
    response = await client.post("/workflows", json=body, headers=user)
    assert response.status_code == 201, response.text
    workflow_id: str = response.json()["id"]
    return workflow_id


async def test_a_press_starts_one_run(client: AsyncClient) -> None:
    alice = await confirmed_user("alice@example.com")
    workflow_id = await save(client, alice, awkfl())
    runner = Runner(tick_seconds=0, run_timeout_seconds=5)
    await runner.tick()  # loaded, nothing pressed yet
    await runner.drain()

    response = await client.post(f"/mobile/workflows/{workflow_id}/press", headers=alice)
    assert response.status_code == 202
    for _ in range(2):
        await runner.tick()
        await runner.drain()

    runs = (await client.get(f"/workflows/{workflow_id}/runs", headers=alice)).json()
    assert [run["status"] for run in runs] == ["success"]
    assert runs[0]["payload"]["pressed_at"]


async def test_only_the_owner_can_press(client: AsyncClient) -> None:
    alice = await confirmed_user("alice@example.com")
    bob = await confirmed_user("bob@example.com")
    workflow_id = await save(client, alice, awkfl())

    assert (
        await client.post(f"/mobile/workflows/{workflow_id}/press", headers=bob)
    ).status_code == 404
    assert (
        await client.post(f"/mobile/workflows/{uuid.uuid4()}/press", headers=alice)
    ).status_code == 404
    assert (await client.post(f"/mobile/workflows/{workflow_id}/press")).status_code == 401


async def test_a_press_is_refused_when_it_could_not_start_the_workflow(client: AsyncClient) -> None:
    alice = await confirmed_user("alice@example.com")
    off = await save(client, alice, awkfl(), enabled=False)
    timer = await save(client, alice, awkfl("builtin.time.interval_elapsed"))

    response = await client.post(f"/mobile/workflows/{off}/press", headers=alice)
    assert response.status_code == 409
    assert "off" in response.json()["detail"]
    response = await client.post(f"/mobile/workflows/{timer}/press", headers=alice)
    assert response.status_code == 409
    assert "Run button" in response.json()["detail"]
