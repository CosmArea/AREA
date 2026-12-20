"""The workflow API: save, list, read, replace and delete .awkfl workflows per user."""

import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import text

from src import security
from src.db import session
from src.db.migrate import apply_migrations

pytestmark = pytest.mark.anyio


def awkfl(next_after_start: str = "log") -> dict[str, Any]:
    return {
        "workflow": {},
        "nodes": [
            {
                "id": "start",
                "type": "control",
                "control": "start",
                "event-type": "builtin.time.interval_elapsed",
                "config": {"interval_sec": 60},
                "next": next_after_start,
            },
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
    await session.engine.dispose()


@pytest.fixture
async def alice() -> dict[str, str]:
    return await confirmed_user("alice@example.com")


async def test_save_then_list_and_read(client: AsyncClient, alice: dict[str, str]) -> None:
    body = {"name": "Tick", "definition": awkfl()}
    created = await client.post("/workflows", json=body, headers=alice)
    assert created.status_code == 201
    saved = created.json()
    assert saved["name"] == "Tick" and saved["enabled"] is True
    assert saved["definition"] == awkfl()

    listed = await client.get("/workflows", headers=alice)
    assert [w["id"] for w in listed.json()] == [saved["id"]]
    assert "definition" not in listed.json()[0]

    read = await client.get(f"/workflows/{saved['id']}", headers=alice)
    assert read.json() == saved


async def test_invalid_workflow_is_refused_and_not_saved(
    client: AsyncClient, alice: dict[str, str]
) -> None:
    body = {"name": "Broken", "definition": awkfl(next_after_start="ghost")}
    response = await client.post("/workflows", json=body, headers=alice)
    assert response.status_code == 400
    assert response.json()["detail"].startswith("Invalid workflow:")
    assert (await client.get("/workflows", headers=alice)).json() == []


async def test_replace_disables_and_revalidates(client: AsyncClient, alice: dict[str, str]) -> None:
    saved = (
        await client.post("/workflows", json={"name": "A", "definition": awkfl()}, headers=alice)
    ).json()
    url = f"/workflows/{saved['id']}"

    replaced = await client.put(
        url, json={"name": "B", "enabled": False, "definition": awkfl()}, headers=alice
    )
    assert replaced.status_code == 200
    assert (replaced.json()["name"], replaced.json()["enabled"]) == ("B", False)

    broken = {"name": "C", "definition": awkfl(next_after_start="ghost")}
    assert (await client.put(url, json=broken, headers=alice)).status_code == 400
    assert (await client.get(url, headers=alice)).json()["name"] == "B"


async def test_delete(client: AsyncClient, alice: dict[str, str]) -> None:
    saved = (
        await client.post("/workflows", json={"name": "A", "definition": awkfl()}, headers=alice)
    ).json()
    url = f"/workflows/{saved['id']}"
    assert (await client.delete(url, headers=alice)).status_code == 204
    assert (await client.get(url, headers=alice)).status_code == 404
    assert (await client.delete(url, headers=alice)).status_code == 404


async def test_other_users_workflows_are_invisible(
    client: AsyncClient, alice: dict[str, str]
) -> None:
    saved = (
        await client.post("/workflows", json={"name": "A", "definition": awkfl()}, headers=alice)
    ).json()
    bob = await confirmed_user("bob@example.com")
    url = f"/workflows/{saved['id']}"

    assert (await client.get("/workflows", headers=bob)).json() == []
    assert (await client.get(url, headers=bob)).status_code == 404
    assert (
        await client.put(url, json={"name": "X", "definition": awkfl()}, headers=bob)
    ).status_code == 404
    assert (await client.delete(url, headers=bob)).status_code == 404
    assert (await client.get(url, headers=alice)).status_code == 200


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer not-a-jwt"},
        {"Authorization": f"Bearer {security.create_access_token(uuid.uuid4())}"},
    ],
    ids=["no token", "garbage token", "unknown user"],
)
async def test_requests_without_a_valid_user_are_refused(
    client: AsyncClient, headers: dict[str, str]
) -> None:
    response = await client.get("/workflows", headers=headers)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


async def test_unconfirmed_user_is_refused(client: AsyncClient) -> None:
    async with session.engine.begin() as conn:
        user_id = (
            await conn.execute(
                text(
                    "INSERT INTO users (email, password_hash) VALUES ('c@example.com', 'x') RETURNING id"
                )
            )
        ).scalar_one()
    headers = {"Authorization": f"Bearer {security.create_access_token(user_id)}"}
    assert (await client.get("/workflows", headers=headers)).status_code == 401


async def test_runs_are_listed_newest_first_for_the_owner_only(
    client: AsyncClient, alice: dict[str, str]
) -> None:
    saved = (
        await client.post("/workflows", json={"name": "A", "definition": awkfl()}, headers=alice)
    ).json()
    async with session.engine.begin() as conn:
        for status, minutes_ago in (("success", 60), ("failed", 1)):
            await conn.execute(
                text(
                    "INSERT INTO runs (workflow_id, status, started_at, error) "
                    "VALUES (:id, :status, now() - make_interval(mins => :ago), NULL)"
                ),
                {"id": uuid.UUID(saved["id"]), "status": status, "ago": minutes_ago},
            )
    url = f"/workflows/{saved['id']}/runs"

    listed = await client.get(url, headers=alice)
    assert [run["status"] for run in listed.json()] == ["failed", "success"]

    bob = await confirmed_user("bob@example.com")
    assert (await client.get(url, headers=bob)).status_code == 404


async def test_recent_runs_cover_all_the_users_workflows(
    client: AsyncClient, alice: dict[str, str]
) -> None:
    bob = await confirmed_user("bob@example.com")
    saved = {}
    for name, headers in (("A", alice), ("B", alice), ("Bob's", bob)):
        body = {"name": name, "definition": awkfl()}
        saved[name] = (await client.post("/workflows", json=body, headers=headers)).json()
    async with session.engine.begin() as conn:
        for name, status, minutes_ago in (
            ("A", "success", 3000),  # two days ago: listed, not counted in the last 24 hours
            ("A", "success", 30),
            ("B", "failed", 10),
            ("Bob's", "failed", 1),
        ):
            await conn.execute(
                text(
                    "INSERT INTO runs (workflow_id, status, started_at) "
                    "VALUES (:id, :status, now() - make_interval(mins => :ago))"
                ),
                {"id": uuid.UUID(saved[name]["id"]), "status": status, "ago": minutes_ago},
            )

    recent = (await client.get("/runs", headers=alice)).json()
    assert [(run["workflow_name"], run["status"]) for run in recent["runs"]] == [
        ("B", "failed"),
        ("A", "success"),
        ("A", "success"),
    ]
    assert recent["runs"][0]["workflow_id"] == saved["B"]["id"]
    assert recent["last_24h"] == {"success": 1, "failed": 1}

    limited = (await client.get("/runs?limit=1", headers=alice)).json()
    assert len(limited["runs"]) == 1
    assert (await client.get("/runs?limit=0", headers=alice)).status_code == 422
    assert (await client.get("/runs")).status_code == 401


async def test_a_timer_workflow_can_be_saved(client: AsyncClient, alice: dict[str, str]) -> None:
    definition = awkfl()
    definition["nodes"][0] |= {"event-type": "timer.daily_at", "config": {"time": "09:30"}}
    response = await client.post(
        "/workflows", json={"name": "Morning", "definition": definition}, headers=alice
    )
    assert response.status_code == 201
