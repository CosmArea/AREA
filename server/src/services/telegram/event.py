"""Action "Message received": starts a workflow when the linked chat sends a message to the bot.

Node config:
- chat_id (required): the chat to listen to. Until chats are linked to accounts (#54), it is set
  in the workflow itself.
- filter (optional): a "/command" the message must start with, or a keyword it must contain
  (case ignored).

Published keys: text, chat_id, message_id, date. The text is passed on as data only: it is never
evaluated. Messages without text (photos, stickers...) are ignored.

Event key: "chat_id:message_id", so a message handed over again (the worker stopped before saving
its offset) does not run the workflow a second time.
"""

import queue
from typing import Any

from pydantic import BaseModel

from src.services.telegram.broker import Broker, Message
from src.services.telegram.broker import broker as default_broker
from src.workflows.event import WorkflowEvent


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


class MessageReceived(WorkflowEvent[MessageReceivedConfig]):
    """One instance per workflow: it holds that workflow's subscription to its chat."""

    name = "Message received"
    description = "Starts the workflow when a Telegram chat sends a message to the AREA bot."

    def __init__(self, broker: Broker = default_broker) -> None:
        super().__init__()
        self._broker = broker
        self._filter = ""
        self._queue: queue.Queue[Message] | None = None
        self._pending: Message | None = None

    def set_config(self, config: MessageReceivedConfig) -> None:
        self._filter = config.filter
        self._queue = self._broker.subscribe(config.chat_id)

    def poll(self) -> bool:
        if self._queue is None:
            return False
        while True:
            try:
                message = self._queue.get_nowait()
            except queue.Empty:
                return False
            text = message.get("text")
            if text is None:
                continue  # a photo, a sticker...: no text to pass on
            if matches(text, self._filter):
                self._pending = message
                return True

    def event_key(self) -> str | None:
        """A message id is unique within its chat, so the pair identifies the message."""
        if self._pending is None:
            return None
        return f"{self._pending['chat']['id']}:{self._pending['message_id']}"

    def fetch_content(self) -> dict[str, Any] | None:
        message, self._pending = self._pending, None
        if message is None:
            return None
        return {
            "text": message.get("text", ""),
            "chat_id": message["chat"]["id"],
            "message_id": message["message_id"],
            "date": message["date"],
        }

    @classmethod
    def config_type(cls) -> type[MessageReceivedConfig]:
        return MessageReceivedConfig

    @classmethod
    def published_keys(cls) -> frozenset[str]:
        return frozenset({"text", "chat_id", "message_id", "date"})
