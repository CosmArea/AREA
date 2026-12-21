"""The workflow whose trigger the runner is polling.

The runner sets it around each poll, like the owner's service tokens (src.oauth.credentials).
asyncio copies it into the thread the poll runs in, so an event that is fed per workflow (a button
pressed in the mobile app) reads only what belongs to its own workflow.
"""

import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

__all__ = ["polling", "workflow_id"]

_workflow: ContextVar[uuid.UUID | None] = ContextVar("current_workflow", default=None)


def workflow_id() -> uuid.UUID | None:
    """The id of the workflow being polled, or None outside the runner."""
    return _workflow.get()


@contextmanager
def polling(workflow: uuid.UUID) -> Iterator[None]:
    """Makes this workflow the current one, until the block ends."""
    reset = _workflow.set(workflow)
    try:
        yield
    finally:
        _workflow.reset(reset)
