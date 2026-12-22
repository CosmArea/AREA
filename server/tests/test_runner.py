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
from src.oauth import credentials
from src.runner import Runner, store
from src.runner.loop import forget_refused_token
from src.workflows import Workflow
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


class GitHubToken(WorkflowReaction):
    """Returns the GitHub token the run sees, as a GitHub reaction would use it."""

    def execute(self, data: Any | None) -> Any | None:
        return {"token": credentials.token("github", "GitHub")}


class RefusedToken(WorkflowReaction):
    """Fails as a service does when it refuses the owner's token."""

    def execute(self, data: Any | None) -> Any | None:
        raise credentials.TokenRefusedError("github", "GitHub refused the token")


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
    monkeypatch.setitem(WORKFLOW_REACTIONS, "test.github_token", GitHubToken)
    monkeypatch.setitem(WORKFLOW_REACTIONS, "test.refused_token", RefusedToken)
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


async def connect_github(workflow_id: uuid.UUID, token: str) -> None:
    """Connects GitHub for the owner of this workflow, as the OAuth2 callback does."""
    async with session.engine.begin() as conn:
        await conn.execute(
            text(
                "INSERT INTO subscriptions (user_id, service_id, access_token) "
                "SELECT w.user_id, s.id, :token FROM workflows w, services s "
                "WHERE w.id = :id AND s.slug = 'github'"
            ),
            {"id": workflow_id, "token": token},
        )


async def github_token(workflow_id: uuid.UUID) -> str | None:
    """The GitHub token stored for the owner of this workflow. None: to connect again."""
    async with session.engine.connect() as conn:
        result = await conn.execute(
            text(
                "SELECT sub.access_token FROM subscriptions sub "
                "JOIN workflows w ON w.user_id = sub.user_id WHERE w.id = :id"
            ),
            {"id": workflow_id},
        )
        token: str | None = result.scalar_one()
        return token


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


async def test_each_workflow_sees_the_tokens_of_its_owner_only() -> None:
    alice = await save(awkfl("test.github_token"))
    bob = await save(awkfl("test.github_token"))
    nobody = await save(awkfl("test.github_token"))
    await connect_github(alice, "gho_alice")
    await connect_github(bob, "gho_bob")

    await ticks(Runner(tick_seconds=0, run_timeout_seconds=5))

    assert {run.payload["token"] for run in await runs(alice)} == {"gho_alice"}
    assert {run.payload["token"] for run in await runs(bob)} == {"gho_bob"}
    not_connected = await runs(nobody)
    assert not_connected
    assert {run.status for run in not_connected} == {"failed"}
    assert all("GitHub is not connected" in run.error for run in not_connected)


async def test_a_token_refused_during_a_run_has_to_be_connected_again() -> None:
    refused = await save(awkfl("test.refused_token"))
    other = await save(awkfl(interval=3600))
    await connect_github(refused, "gho_revoked")
    await connect_github(other, "gho_works")

    await ticks(Runner(tick_seconds=0, run_timeout_seconds=5))

    [run] = await runs(refused)
    assert (run.status, run.error) == ("failed", "TokenRefusedError: GitHub refused the token")
    assert await github_token(refused) is None
    assert await github_token(other) == "gho_works"


async def test_a_token_refused_during_a_poll_has_to_be_connected_again(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def refused(self: Workflow) -> None:
        raise credentials.TokenRefusedError("github", "GitHub refused the token")

    monkeypatch.setattr(Workflow, "poll_start_async", refused)
    workflow_id = await save(awkfl())
    await connect_github(workflow_id, "gho_revoked")

    await ticks(Runner(tick_seconds=0, run_timeout_seconds=5), count=1)

    assert await github_token(workflow_id) is None


async def test_a_late_refusal_does_not_erase_a_new_connection() -> None:
    workflow_id = await save(awkfl(interval=3600))
    await connect_github(workflow_id, "gho_new")
    async with session.engine.connect() as conn:
        result = await conn.execute(
            text("SELECT user_id FROM workflows WHERE id = :id"), {"id": workflow_id}
        )
        owner = result.scalar_one()

    with credentials.owner_tokens({"github": "gho_old"}):
        await forget_refused_token(owner, credentials.TokenRefusedError("github", "refused"))

    assert await github_token(workflow_id) == "gho_new"


async def test_no_tokens_outside_a_workflow() -> None:
    with pytest.raises(credentials.NotConnectedError):
        credentials.token("github", "GitHub")
    with credentials.owner_tokens({"github": "gho_x"}):
        assert credentials.token("github", "GitHub") == "gho_x"
    with pytest.raises(credentials.NotConnectedError):
        credentials.token("github", "GitHub")
