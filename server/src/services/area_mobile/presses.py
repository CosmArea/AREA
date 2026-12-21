"""The presses of the Run button of the mobile app, waiting for their workflow's next poll."""

import threading
import uuid
from collections import defaultdict, deque
from datetime import UTC, datetime

__all__ = ["press", "take"]

# shortcut: kept in memory, like the Telegram broker: a press accepted in the few seconds before a
# server restart is lost. Store presses in a table if a single server ever becomes several.
_lock = threading.Lock()
_waiting: defaultdict[uuid.UUID, deque[datetime]] = defaultdict(deque)


def press(workflow_id: uuid.UUID) -> datetime:
    """Records a press for this workflow and returns its time."""
    pressed_at = datetime.now(UTC)
    with _lock:
        _waiting[workflow_id].append(pressed_at)
    return pressed_at


def take(workflow_id: uuid.UUID) -> datetime | None:
    """The oldest press not yet handled for this workflow, removed from the queue."""
    with _lock:
        waiting = _waiting.get(workflow_id)
        if not waiting:
            return None
        pressed_at = waiting.popleft()
        if not waiting:
            del _waiting[workflow_id]
        return pressed_at
