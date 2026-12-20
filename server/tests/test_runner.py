"""The runner polls enabled workflows from the database, runs those that fire and records each run."""

import asyncio
import threading
import time
import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from sqlalchemy import bindparam, text
from sqlalchemy.dialects.postgresql import JSONB

from src.db import session
from src.db.migrate import apply_migrations
from src.runner import Runner, store
from src.workflows.reaction import WORKFLOW_REACTIONS, WorkflowReaction

pytestmark = pytest.mark.anyio

FAST = 0.01  # seconds between two fires of the test trigger


class Fail(WorkflowReaction):
    def execute(self, data: Any | None) -> Any | None:
        raise RuntimeError("partner API answered 503")


class Slow(WorkflowReaction):
    def execute(self, data: Any | None) -> Any | None:
        time.sleep(0.3)
        return data


class Stuck(WorkflowReaction):
    """Blocks its thread until the test lets it go."""

    release = threading.Event()

    def execute(self, data: Any | None) -> Any | None:
        self.release.wait(timeout=10)
        return data


class StuckThenFail(Stuck):
    def execute(self, data: Any | None) -> Any | None:
        super().execute(data)
        raise RuntimeError("partner API answered 503")


def awkfl(reaction: str = "builtin.logs.new_message", interval: float = FAST) -> dict[str, Any]:
    return {
        "workflow": {},
        "nodes": [
            {
                "id": "start",
                "type": "control",
                "control": "start",
                "event-type": "builtin.time.interval_elapsed",
                "config": {"interval_sec": interval},
                "next": "react",
            },
            {"id": "react", "type": "reaction", "reaction-type": reaction, "next": "end"},
            {"id": "end", "type": "control", "control": "end"},
        ],
    }


@pytest.fixture(autouse=True)
async def empty_db(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[None]:
    import src.api.main  # noqa: F401 (registers the builtin events and reactions)

    monkeypatch.setitem(WORKFLOW_REACTIONS, "test.fail", Fail)
    monkeypatch.setitem(WORKFLOW_REACTIONS, "test.slow", Slow)
    monkeypatch.setitem(WORKFLOW_REACTIONS, "test.stuck", Stuck)
    monkeypatch.setitem(WORKFLOW_REACTIONS, "test.stuck_then_fail", StuckThenFail)
    async with session.engine.begin() as conn:
        await apply_migrations(conn)
        await conn.execute(text("TRUNCATE users CASCADE"))
    yield
    await session.engine.dispose()


async def save(definition: dict[str, Any], enabled: bool = True) -> uuid.UUID:
    async with session.engine.begin() as conn:
        user = (
            await conn.execute(
                text(
                    "INSERT INTO users (email, password_hash) "
                    "VALUES (gen_random_uuid() || '@example.com', 'x') RETURNING id"
                )
            )
        ).scalar_one()
        workflow_id: uuid.UUID = (
            await conn.execute(
                text(
                    "INSERT INTO workflows (user_id, name, enabled, definition) "
                    "VALUES (:user, 'w', :enabled, :definition) RETURNING id"
                ).bindparams(bindparam("definition", type_=JSONB)),
                {"user": user, "enabled": enabled, "definition": definition},
            )
        ).scalar_one()
    return workflow_id


async def runs(workflow_id: uuid.UUID) -> list[Any]:
    async with session.engine.connect() as conn:
        result = await conn.execute(
            text("SELECT status, payload, error FROM runs WHERE workflow_id = :id"),
            {"id": workflow_id},
        )
        return list(result)


async def ticks(runner: Runner, count: int = 2) -> None:
    """Ticks with a pause longer than the trigger interval, then waits for the runs."""
    for _ in range(count):
        await runner.tick()
        await asyncio.sleep(FAST * 2)
    await runner.drain()


async def test_a_workflow_that_fires_is_run_and_recorded() -> None:
    workflow_id = await save(awkfl())
    await ticks(Runner(tick_seconds=0, run_timeout_seconds=5))

    [run] = await runs(workflow_id)
    assert run.status == "success"
    assert run.payload["interval_sec"] == FAST
    assert run.error is None


async def test_a_failing_reaction_records_a_failed_run() -> None:
    workflow_id = await save(awkfl("test.fail"))
    await ticks(Runner(tick_seconds=0, run_timeout_seconds=5))

    [run] = await runs(workflow_id)
    assert (run.status, run.error) == ("failed", "RuntimeError: partner API answered 503")


async def test_a_run_past_the_timeout_is_recorded_as_failed() -> None:
    workflow_id = await save(awkfl("test.slow"))
    await ticks(Runner(tick_seconds=0, run_timeout_seconds=0.05))

    [run] = await runs(workflow_id)
    assert (run.status, run.error) == ("failed", "timed out after 0.05 seconds")


async def test_a_running_workflow_is_not_started_again() -> None:
    workflow_id = await save(awkfl("test.slow"))
    await ticks(Runner(tick_seconds=0, run_timeout_seconds=5), count=4)

    assert len(await runs(workflow_id)) == 1


async def test_a_timed_out_workflow_waits_for_its_thread_before_running_again() -> None:
    workflow_id = await save(awkfl("test.stuck"))
    runner = Runner(tick_seconds=0, run_timeout_seconds=0.05)
    Stuck.release.clear()
    try:
        await runner.tick()  # loads the workflow, its interval starts now
        await asyncio.sleep(FAST * 2)
        await runner.tick()
        for _ in range(200):
            if [run.status for run in await runs(workflow_id)] == ["failed"]:
                break
            await asyncio.sleep(FAST)

        # The run is recorded as failed, but its thread still works: no second run yet.
        for _ in range(3):
            await asyncio.sleep(FAST * 2)
            await runner.tick()
        assert len(await runs(workflow_id)) == 1
    finally:
        Stuck.release.set()
        await runner.drain()

    await asyncio.sleep(FAST * 2)
    await runner.tick()
    await runner.drain()
    assert len(await runs(workflow_id)) == 2


async def test_disabled_and_broken_workflows_are_skipped_others_still_run() -> None:
    disabled = await save(awkfl(), enabled=False)
    broken = await save({"workflow": {}, "nodes": []})
    healthy = await save(awkfl())
    runner = Runner(tick_seconds=0, run_timeout_seconds=5)
    await ticks(runner)

    assert await runs(disabled) == []
    assert await runs(broken) == []
    assert [run.status for run in await runs(healthy)] == ["success"]
    assert runner.loaded[broken].workflow is None


async def test_the_trigger_keeps_its_state_until_the_workflow_is_saved_again() -> None:
    workflow_id = await save(awkfl(interval=3600))
    runner = Runner(tick_seconds=0, run_timeout_seconds=5)
    await runner.tick()
    first = runner.loaded[workflow_id].workflow
    await runner.tick()
    assert runner.loaded[workflow_id].workflow is first

    async with session.engine.begin() as conn:
        await conn.execute(
            text("UPDATE workflows SET updated_at = now() WHERE id = :id"), {"id": workflow_id}
        )
    await runner.tick()
    assert runner.loaded[workflow_id].workflow is not first


async def test_a_disabled_or_deleted_workflow_is_dropped() -> None:
    workflow_id = await save(awkfl(interval=3600))
    runner = Runner(tick_seconds=0, run_timeout_seconds=5)
    await runner.tick()
    assert workflow_id in runner.loaded

    async with session.engine.begin() as conn:
        await conn.execute(
            text("UPDATE workflows SET enabled = false WHERE id = :id"), {"id": workflow_id}
        )
    await runner.tick()
    assert workflow_id not in runner.loaded


async def test_runs_interrupted_by_a_killed_server_are_recorded_as_failed() -> None:
    interrupted = await save(awkfl(interval=3600))
    finished = await save(awkfl(interval=3600))
    await store.start_run(interrupted)
    await store.finish_run(await store.start_run(finished), "success")

    await Runner(tick_seconds=0, run_timeout_seconds=5).recover()

    [run] = await runs(interrupted)
    assert (run.status, run.error) == (
        "failed",
        "interrupted: the server stopped during the run",
    )
    assert [run.status for run in await runs(finished)] == ["success"]


async def test_an_error_after_the_timeout_is_logged(caplog: pytest.LogCaptureFixture) -> None:
    workflow_id = await save(awkfl("test.stuck_then_fail"))
    runner = Runner(tick_seconds=0, run_timeout_seconds=0.05)
    Stuck.release.clear()
    try:
        await runner.tick()  # loads the workflow, its interval starts now
        await asyncio.sleep(FAST * 2)
        await runner.tick()
        for _ in range(200):
            if [run.status for run in await runs(workflow_id)] == ["failed"]:
                break
            await asyncio.sleep(FAST)
    finally:
        Stuck.release.set()
        await runner.drain()

    assert "failed after its timeout: RuntimeError('partner API answered 503')" in caplog.text
    [run] = await runs(workflow_id)
    assert run.error == "timed out after 0.05 seconds"
