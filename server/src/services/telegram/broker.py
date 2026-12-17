"""In-memory fan-out from the polling worker to the workflows that listen to a chat.

The worker runs in the API's event loop and the workflow engine polls from its own threads, so
every message goes through a thread-safe queue.Queue.

Subscriptions are weak: each workflow's event holds its own queue, and when that event is dropped
(the workflow is saved again, disabled or deleted), its queue disappears from the broker too.
"""

import queue
import threading
import weakref
from typing import Any

Message = dict[str, Any]


class Broker:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._queues: dict[int, weakref.WeakSet[queue.Queue[Message]]] = {}

    def subscribe(self, chat_id: int) -> queue.Queue[Message]:
        """A new queue that receives every message of this chat from now on."""
        q: queue.Queue[Message] = queue.Queue()
        with self._lock:
            self._queues.setdefault(chat_id, weakref.WeakSet()).add(q)
        return q

    def publish(self, message: Message) -> bool:
        """Hands the message to every listener of its chat. False when nobody listens."""
        chat_id = message["chat"]["id"]
        with self._lock:
            listeners = list(self._queues.get(chat_id, ()))
        for q in listeners:
            q.put(message)
        return bool(listeners)


broker = Broker()
