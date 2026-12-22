"""The runner: polls the trigger of every enabled workflow and runs the ones that fire."""

import asyncio
import logging
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from src.db.session import SessionLocal
from src.oauth import credentials
from src.oauth import store as connections
from src.workflows import ParseError, Workflow, current

from . import dedup, store

log = logging.getLogger(__name__)

PURGE_EVERY_SECONDS = 24 * 60 * 60


@dataclass
class Loaded:
    owner: uuid.UUID
    updated_at: datetime
    workflow: Workflow | None  # None when the stored definition no longer loads


def log_late_error(execution: asyncio.Task[Any]) -> None:
    """The run is already recorded as timed out: its late error only goes to the logs."""
    if not execution.cancelled() and (error := execution.exception()) is not None:
        log.warning("a run failed after its timeout: %r", error)


async def forget_refused_token(owner: uuid.UUID, error: BaseException) -> None:
    """
    When a service refused the owner's token, asks the owner to connect again. Called where the
    owner's tokens are still set: it reads which token was used.
    """
    if not isinstance(error, credentials.TokenRefusedError):
        return
    try:
        used = credentials.token(error.service, error.service)
        async with SessionLocal() as session:
            if await connections.forget_refused(session, owner, error.service, used):
                log.warning("%s refused the token of user %s: to reconnect", error.service, owner)
    except Exception:
        log.exception("could not mark %s of user %s as to reconnect", error.service, owner)


class Runner:
    def __init__(self, tick_seconds: float, run_timeout_seconds: float) -> None:
        self.tick_seconds = tick_seconds
        self.run_timeout_seconds = run_timeout_seconds
        self.loaded: dict[uuid.UUID, Loaded] = {}
        self.running: dict[uuid.UUID, asyncio.Task[None]] = {}
        self.next_purge = 0.0  # monotonic time of the next purge of handled events

    async def recover(self) -> None:
        """Records as failed the runs interrupted when the previous server stopped."""
        interrupted = await store.fail_interrupted_runs()
        if interrupted:
            log.warning("%d interrupted run(s) recorded as failed", interrupted)

    async def sync(self) -> dict[uuid.UUID, dict[str, str]]:
        """
        Mirrors the enabled workflows of the database. A workflow is loaded again only when
        it was saved since, so its trigger keeps its state (an interval timer, a last seen
        message) from one tick to the next. Each one is loaded with its owner's service tokens,
        returned by user.
        """
        rows = await store.enabled_workflows()
        tokens = await store.service_tokens() if rows else {}
        for row in rows:
            current = self.loaded.get(row.id)
            if current is not None and current.updated_at == row.updated_at:
                continue
            try:
                with credentials.owner_tokens(tokens.get(row.user_id, {})):
                    workflow: Workflow | None = Workflow.from_data(row.definition)
            except ParseError as err:
                log.warning("workflow %s does not load, skipped: %s", row.id, err.base)
                workflow = None
            self.loaded[row.id] = Loaded(row.user_id, row.updated_at, workflow)
        for gone in self.loaded.keys() - {row.id for row in rows}:
            del self.loaded[gone]
        return tokens

    async def tick(self) -> None:
        """Polls every loaded workflow that is not already running, and starts those due."""
        tokens = await self.sync()
        for workflow_id, loaded in self.loaded.items():
            if loaded.workflow is None or workflow_id in self.running:
                continue
            # The poll and the run see the tokens of this workflow's owner only, and its own id.
            with (
                credentials.owner_tokens(tokens.get(loaded.owner, {})),
                current.polling(workflow_id),
            ):
                await self.poll_and_start(workflow_id, loaded.owner, loaded.workflow)

    async def poll_and_start(
        self, workflow_id: uuid.UUID, owner: uuid.UUID, workflow: Workflow
    ) -> None:
        try:
            due = await workflow.poll_start_async()
        except Exception as err:
            log.exception("polling workflow %s failed", workflow_id)
            await forget_refused_token(owner, err)
            return
        if due is None or not await self.first_time(workflow_id, workflow):
            return
        # The task copies the current context, the owner's tokens included.
        task = asyncio.create_task(self.run(workflow_id, owner, workflow))
        self.running[workflow_id] = task
        task.add_done_callback(self.forget(workflow_id))

    async def first_time(self, workflow_id: uuid.UUID, workflow: Workflow) -> bool:
        """
        Claims the event that just fired, so it never runs twice, even after a restart. An event
        without a key (a timer tick) always runs. When the claim fails, the event is skipped:
        a missed event is better than one handled twice.
        """
        key = workflow.event.event_key()
        if key is None:
            return True
        try:
            if await dedup.claim_event(workflow_id, key):
                return True
        except Exception:
            log.exception("could not claim event %s of workflow %s, skipped", key, workflow_id)
            return False
        log.info("event %s of workflow %s was already handled, skipped", key, workflow_id)
        return False

    def forget(self, workflow_id: uuid.UUID) -> Callable[[asyncio.Task[None]], None]:
        def done(_: asyncio.Task[None]) -> None:
            self.running.pop(workflow_id, None)

        return done

    async def run(self, workflow_id: uuid.UUID, owner: uuid.UUID, workflow: Workflow) -> None:
        """Runs a workflow once and records the run, whatever happens."""
        try:
            run_id = await store.start_run(workflow_id)
        except Exception:
            log.exception("could not record a run of workflow %s", workflow_id)
            return
        execution = asyncio.create_task(workflow.execute_async())
        try:
            await self.record(run_id, workflow_id, execution)
        finally:
            # A thread cannot be killed: after a timeout, the workflow stays in `running` until
            # its thread returns, so a second run never overlaps the first.
            await asyncio.wait({execution})
        if not execution.cancelled() and (error := execution.exception()) is not None:
            await forget_refused_token(owner, error)

    async def record(
        self, run_id: uuid.UUID, workflow_id: uuid.UUID, execution: asyncio.Task[Any]
    ) -> None:
        """Records how an execution ends, or that it timed out, without stopping it."""
        done, _ = await asyncio.wait({execution}, timeout=self.run_timeout_seconds)
        if not done:
            log.warning("run %s of workflow %s timed out", run_id, workflow_id)
            execution.add_done_callback(log_late_error)
            error = f"timed out after {self.run_timeout_seconds:g} seconds"
            await store.finish_run(run_id, "failed", error=error)
            return
        try:
            output = execution.result()
        except Exception as err:
            log.warning("run %s of workflow %s failed: %r", run_id, workflow_id, err)
            await store.finish_run(run_id, "failed", error=f"{type(err).__name__}: {err}")
        else:
            await store.finish_run(run_id, "success", payload=output)

    async def drain(self) -> None:
        """Waits for the runs in progress."""
        await asyncio.gather(*self.running.values(), return_exceptions=True)

    async def purge(self) -> None:
        """Deletes the old keys of handled events, at most once every PURGE_EVERY_SECONDS."""
        if time.monotonic() < self.next_purge:
            return
        self.next_purge = time.monotonic() + PURGE_EVERY_SECONDS
        purged = await dedup.purge_handled_events()
        if purged:
            log.info("purged %d handled event(s) older than %s", purged, dedup.RETENTION)

    async def forever(self) -> None:
        log.info("runner started, tick every %g seconds", self.tick_seconds)
        while True:
            try:
                await self.purge()
                await self.tick()
            except Exception:
                log.exception("runner tick failed")
            await asyncio.sleep(self.tick_seconds)
