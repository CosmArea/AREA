"""The runner: polls the trigger of every enabled workflow and runs the ones that fire."""

import asyncio
import logging
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from src.oauth import credentials
from src.workflows import ParseError, Workflow

from . import store

log = logging.getLogger(__name__)


@dataclass
class Loaded:
    owner: uuid.UUID
    updated_at: datetime
    workflow: Workflow | None  # None when the stored definition no longer loads


def log_late_error(execution: asyncio.Task[Any]) -> None:
    """The run is already recorded as timed out: its late error only goes to the logs."""
    if not execution.cancelled() and (error := execution.exception()) is not None:
        log.warning("a run failed after its timeout: %r", error)


class Runner:
    def __init__(self, tick_seconds: float, run_timeout_seconds: float) -> None:
        self.tick_seconds = tick_seconds
        self.run_timeout_seconds = run_timeout_seconds
        self.loaded: dict[uuid.UUID, Loaded] = {}
        self.running: dict[uuid.UUID, asyncio.Task[None]] = {}

    async def recover(self) -> None:
        """Records as failed the runs interrupted when the previous server stopped."""
        interrupted = await store.fail_interrupted_runs()
        if interrupted:
            log.warning("%d interrupted run(s) recorded as failed", interrupted)

    async def sync(self) -> None:
        """
        Mirrors the enabled workflows of the database. A workflow is loaded again only when
        it was saved since, so its trigger keeps its state (an interval timer, a last seen
        message) from one tick to the next.
        """
        rows = await store.enabled_workflows()
        for row in rows:
            current = self.loaded.get(row.id)
            if current is not None and current.updated_at == row.updated_at:
                continue
            try:
                workflow: Workflow | None = Workflow.from_data(row.definition)
            except ParseError as err:
                log.warning("workflow %s does not load, skipped: %s", row.id, err.base)
                workflow = None
            self.loaded[row.id] = Loaded(row.user_id, row.updated_at, workflow)
        for gone in self.loaded.keys() - {row.id for row in rows}:
            del self.loaded[gone]

    async def tick(self) -> None:
        """Polls every loaded workflow that is not already running, and starts those due."""
        await self.sync()
        tokens = await store.service_tokens() if self.loaded else {}
        for workflow_id, loaded in self.loaded.items():
            if loaded.workflow is None or workflow_id in self.running:
                continue
            # The poll and the run see the tokens of this workflow's owner only.
            with credentials.owner_tokens(tokens.get(loaded.owner, {})):
                await self.poll_and_start(workflow_id, loaded.workflow)

    async def poll_and_start(self, workflow_id: uuid.UUID, workflow: Workflow) -> None:
        try:
            due = await workflow.poll_start_async()
        except Exception:
            log.exception("polling workflow %s failed", workflow_id)
            return
        if due is not None:
            # The task copies the current context, the owner's tokens included.
            task = asyncio.create_task(self.run(workflow_id, workflow))
            self.running[workflow_id] = task
            task.add_done_callback(self.forget(workflow_id))

    def forget(self, workflow_id: uuid.UUID) -> Callable[[asyncio.Task[None]], None]:
        def done(_: asyncio.Task[None]) -> None:
            self.running.pop(workflow_id, None)

        return done

    async def run(self, workflow_id: uuid.UUID, workflow: Workflow) -> None:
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

    async def forever(self) -> None:
        log.info("runner started, tick every %g seconds", self.tick_seconds)
        while True:
            try:
                await self.tick()
            except Exception:
                log.exception("runner tick failed")
            await asyncio.sleep(self.tick_seconds)
