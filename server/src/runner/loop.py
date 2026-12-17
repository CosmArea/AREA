"""The runner: polls the trigger of every enabled workflow and runs the ones that fire."""

import asyncio
import logging
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from src.workflows import ParseError, Workflow

from . import store

log = logging.getLogger(__name__)


@dataclass
class Loaded:
    updated_at: datetime
    workflow: Workflow | None  # None when the stored definition no longer loads


class Runner:
    def __init__(self, tick_seconds: float, run_timeout_seconds: float) -> None:
        self.tick_seconds = tick_seconds
        self.run_timeout_seconds = run_timeout_seconds
        self.loaded: dict[uuid.UUID, Loaded] = {}
        self.running: dict[uuid.UUID, asyncio.Task[None]] = {}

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
            self.loaded[row.id] = Loaded(row.updated_at, workflow)
        for gone in self.loaded.keys() - {row.id for row in rows}:
            del self.loaded[gone]
