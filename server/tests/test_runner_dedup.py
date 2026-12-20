"""Event deduplication (#81): an event with a key runs its workflow once, even after a restart."""

import asyncio
import uuid
from collections.abc import AsyncIterator
from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy import bindparam, text
from sqlalchemy.dialects.postgresql import JSONB

from src.db import session
from src.db.migrate import apply_migrations
from src.runner import Runner, dedup
from src.workflows.event import WORKFLOW_EVENTS, WorkflowEvent

pytestmark = pytest.mark.anyio


class SameEvent(WorkflowEvent):
    """Fires on every poll with the key of its config, like a service that hands an event back."""

    def set_config(self, config: dict[str, Any]) -> None:
        self.key = config["key"]

    def poll(self) -> bool:
        return True

    def event_key(self) -> str | None:
        return None if self.key is None else str(self.key)

    def fetch_content(self) -> Any | None:
        return {"key": self.key}


def awkfl(key: str | None) -> dict[str, Any]:
    return {
        "workflow": {},
        "nodes": [
            {
                "id": "start",
                "type": "control",
                "control": "start",
                "event-type": "test.same_event",
                "config": {"key": key},
                "next": "end",
            },
            {"id": "end", "type": "control", "control": "end"},
        ],
    }


@pytest.fixture(autouse=True)
async def empty_db(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[None]:
    monkeypatch.setitem(WORKFLOW_EVENTS, "test.same_event", SameEvent)
    async with session.engine.begin() as conn:
        await apply_migrations(conn)
        await conn.execute(text("TRUNCATE users CASCADE"))
    yield
    # Each test has its own event loop: the pooled connections belong to the previous one.
    await session.engine.dispose()


async def save(key: str | None = "message-1") -> uuid.UUID:
    async with session.engine.begin() as conn:
        user = await conn.scalar(
            text(
                "INSERT INTO users (email, password_hash) "
                "VALUES (gen_random_uuid() || '@example.com', 'x') RETURNING id"
            )
        )
        workflow_id: uuid.UUID = await conn.scalar(
            text(
                "INSERT INTO workflows (user_id, name, definition) "
                "VALUES (:user, 'w', :definition) RETURNING id"
            ).bindparams(bindparam("definition", type_=JSONB)),
            {"user": user, "definition": awkfl(key)},
        )
    return workflow_id


async def run_count(workflow_id: uuid.UUID) -> int:
    async with session.engine.connect() as conn:
        count = await conn.scalar(
            text("SELECT count(*) FROM runs WHERE workflow_id = :id"), {"id": workflow_id}
        )
    return int(count)


async def ticks(runner: Runner, count: int = 3) -> None:
    for _ in range(count):
        await runner.tick()
        await runner.drain()


def new_runner() -> Runner:
    return Runner(tick_seconds=0, run_timeout_seconds=5)


async def test_the_hash_key_does_not_depend_on_field_order() -> None:
    assert dedup.hash_event_key({"a": 1, "b": "x"}) == dedup.hash_event_key({"b": "x", "a": 1})
    assert dedup.hash_event_key({"a": 1}) != dedup.hash_event_key({"a": 2})


async def test_an_event_polled_again_runs_once() -> None:
    workflow_id = await save()
    await ticks(new_runner())

    assert await run_count(workflow_id) == 1


async def test_a_restart_does_not_run_a_handled_event_again() -> None:
    workflow_id = await save()
    await ticks(new_runner())
    # A new runner has no memory: only the database knows the event was handled.
    await ticks(new_runner())

    assert await run_count(workflow_id) == 1


async def test_each_new_key_runs() -> None:
    workflow_id = await save()
    runner = new_runner()
    await ticks(runner)
    loaded = runner.loaded[workflow_id].workflow
    assert loaded is not None
    loaded.event.set_config({"key": "message-2"})
    await ticks(runner)

    assert await run_count(workflow_id) == 2


async def test_an_event_without_a_key_runs_every_time() -> None:
    workflow_id = await save(key=None)
    await ticks(new_runner())

    assert await run_count(workflow_id) == 3


async def test_two_runners_at_the_same_time_run_an_event_once() -> None:
    workflow_id = await save()
    await asyncio.gather(*(ticks(new_runner(), count=1) for _ in range(5)))

    assert await run_count(workflow_id) == 1


async def test_a_failed_claim_skips_the_event(monkeypatch: pytest.MonkeyPatch) -> None:
    async def database_down(workflow_id: uuid.UUID, key: str) -> bool:
        raise ConnectionError("database down")

    monkeypatch.setattr(dedup, "claim_event", database_down)
    workflow_id = await save()
    await ticks(new_runner())

    assert await run_count(workflow_id) == 0


async def test_keys_are_kept_per_workflow() -> None:
    first, second = await save(), await save()
    assert await dedup.claim_event(first, "message-1")
    assert await dedup.claim_event(second, "message-1")
    assert not await dedup.claim_event(first, "message-1")


async def test_a_deleted_workflow_claims_nothing() -> None:
    assert not await dedup.claim_event(uuid.uuid4(), "message-1")


async def test_the_purge_deletes_only_keys_older_than_the_retention() -> None:
    workflow_id = await save()
    assert await dedup.claim_event(workflow_id, "old")
    assert await dedup.claim_event(workflow_id, "recent")
    async with session.engine.begin() as conn:
        await conn.execute(
            text(
                "UPDATE handled_events SET handled_at = now() - interval '31 days' "
                "WHERE event_key = 'old'"
            )
        )

    assert await dedup.purge_handled_events() == 1
    assert await dedup.claim_event(workflow_id, "old")  # purged: it would be new again
    assert not await dedup.claim_event(workflow_id, "recent")


async def test_the_runner_purges_at_most_once_a_day(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[timedelta] = []

    async def purge(retention: timedelta = dedup.RETENTION) -> int:
        calls.append(retention)
        return 0

    monkeypatch.setattr(dedup, "purge_handled_events", purge)
    runner = new_runner()
    await runner.purge()
    await runner.purge()

    assert calls == [dedup.RETENTION]
