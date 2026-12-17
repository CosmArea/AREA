"""Action "Message received": starts a workflow when the linked chat sends a message to the bot.

Node config:
- chat_id (required): the chat to listen to. Until chats are linked to accounts (#54), it is set
  in the workflow itself.
- filter (optional): a "/command" the message must start with, or a keyword it must contain
  (case ignored).

Published keys: text, chat_id, message_id, date. The text is passed on as data only: it is never
evaluated.
"""

import queue
import threading
from typing import Any

from pydantic import BaseModel

from src.services.telegram.broker import Broker, Message
from src.services.telegram.broker import broker as default_broker
from src.workflows.event import WorkflowEvent

# One subscription per (chat, filter): two workflows listening to the same chat with the same
# filter share it, because the engine polls one shared event instance for every workflow.
Key = tuple[int, str]


def matches(text: str, filter_: str) -> bool:
    if not filter_:
        return True
    if filter_.startswith("/"):
        command = text.split(maxsplit=1)[0] if text.strip() else ""
        # "/cmd@AreaBot" is how Telegram writes a command aimed at one bot in a group.
        return command.split("@", 1)[0].lower() == filter_.lower()
    return filter_.lower() in text.lower()


class MessageReceivedConfig(BaseModel):
    chat_id: int
    filter: str = ""


def parse_config(config: Any | None) -> Key:
    if not isinstance(config, dict) or "chat_id" not in config:
        raise ValueError("telegram-message-received needs a 'chat_id' in its config")
    return int(config["chat_id"]), str(config.get("filter") or "")


class MessageReceived(WorkflowEvent):
    def __init__(self, broker: Broker = default_broker) -> None:
        self._broker = broker
        self._lock = threading.Lock()
        self._queues: dict[Key, queue.Queue[Message]] = {}
        self._pending: dict[Key, Message] = {}

    def poll(self, config: Any | None = None) -> bool:
        key = parse_config(config)
        with self._lock:
            if key not in self._queues:
                self._queues[key] = self._broker.subscribe(key[0])
            q = self._queues[key]
        while True:
            try:
                message = q.get_nowait()
            except queue.Empty:
                return False
            if matches(message.get("text", ""), key[1]):
                with self._lock:
                    self._pending[key] = message
                return True

    def fetch_content(self, config: Any | None = None) -> Any | None:
        key = parse_config(config)
        with self._lock:
            message = self._pending.pop(key, None)
        if message is None:
            return None
        return {
            "text": message.get("text", ""),
            "chat_id": message["chat"]["id"],
            "message_id": message["message_id"],
            "date": message["date"],
        }

    def copy(self) -> MessageReceived:
        return MessageReceived(self._broker)
