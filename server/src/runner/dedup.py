"""Event deduplication: each event starts its workflow once, even after a server restart.

The runner claims the key of every event that fires (WorkflowEvent.event_key) before running the
workflow. The keys are stored in the handled_events table (004_handled_events.sql), whose primary
key makes the claim atomic: two pollers, or a poll after a restart, cannot both run the same event.
"""

import hashlib
import json
import uuid
from collections.abc import Mapping
from datetime import timedelta

from sqlalchemy import text

from src.db.session import SessionLocal

# How long a key is kept. It must be longer than the age of the oldest event a service can still
# hand back, or that event would look new again once its key is purged.
RETENTION = timedelta(days=30)


def hash_event_key(fields: Mapping[str, object]) -> str:
    """The key of an event that has no id of its own, built from the fields that make it unique."""
    canonical = json.dumps(fields, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode()).hexdigest()


async def claim_event(workflow_id: uuid.UUID, key: str) -> bool:
    """
    Records that the workflow handles this event. True the first time only: the caller runs the
    workflow then. False when the key was already claimed, or the workflow was deleted meanwhile.
    """
    async with SessionLocal() as session:
        # Selecting from workflows turns a deleted workflow into "nothing to claim" instead of a
        # foreign key error; ON CONFLICT turns a key already claimed into "nothing returned".
        claimed = await session.scalar(
            text(
                "INSERT INTO handled_events (workflow_id, event_key) "
                "SELECT id, :key FROM workflows WHERE id = :id "
                "ON CONFLICT DO NOTHING RETURNING event_key"
            ),
            {"id": workflow_id, "key": key},
        )
        await session.commit()
    return claimed is not None


async def purge_handled_events(retention: timedelta = RETENTION) -> int:
    """Deletes the keys older than the retention. Returns how many were deleted."""
    async with SessionLocal() as session:
        result = await session.execute(
            text(
                "DELETE FROM handled_events "
                "WHERE handled_at < now() - CAST(:retention AS INTERVAL) RETURNING 1"
            ),
            {"retention": retention},
        )
        await session.commit()
        return len(result.all())
