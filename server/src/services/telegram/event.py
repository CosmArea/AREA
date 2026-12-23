"""Action "Message received": starts a workflow when the linked chat sends a message to the bot.

The chat is the one the workflow's owner linked to their account (link.py), never a chat named in
the workflow: a user cannot read someone else's messages.

Node config:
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

from src.oauth import credentials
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
    filter: str = ""


class MessageReceived(WorkflowEvent[MessageReceivedConfig]):
    """One instance per workflow: it holds that workflow's subscription to its owner's chat."""

    name = "Message received"
    description = "Starts the workflow when you send a message to the AREA bot on Telegram."

    def __init__(self, broker: Broker = default_broker) -> None:
        super().__init__()
        self._broker = broker
        self._filter = ""
        self._chat_id: int | None = None
        self._queue: queue.Queue[Message] | None = None
        self._pending: Message | None = None

    def set_config(self, config: MessageReceivedConfig) -> None:
        self._filter = config.filter
        # The runner loads the workflows before the worker starts, so this first subscription
        # gets the messages sent while the server was stopped.
        self._follow_linked_chat()

    def _follow_linked_chat(self) -> None:
        """Listens to the chat linked now: the owner may link another one, or disconnect."""
        try:
            chat_id = int(credentials.token("telegram", "Telegram"))
        except credentials.NotConnectedError:
            self._chat_id = self._queue = None
            return
        if chat_id != self._chat_id:
            self._chat_id = chat_id
            self._queue = self._broker.subscribe(chat_id)

    def poll(self) -> bool:
        self._follow_linked_chat()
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
