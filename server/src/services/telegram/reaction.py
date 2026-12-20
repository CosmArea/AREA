"""REAction "Send message": sends text to a Telegram chat.

Node config:
- chat_id (required): the chat to write to. Until chats are linked to accounts (#54), it is set
  in the workflow itself.
- text (optional): the text to send. Without it, the node's input is sent: a string, or the
  "text" key of an object (e.g. the output of "Message received"). An empty text is refused, since
  Telegram rejects it.

Rule for long texts: Telegram accepts 4096 characters per message, so a longer text is split
into 4096-character parts, sent in order. The published message_id is the last part's.

Published key: message_id.
"""

import functools
import logging
from collections.abc import Callable
from typing import Any

from pydantic import BaseModel, Field

from src.services.telegram.client import BotBlocked, TelegramClient, client_from_env
from src.workflows.reaction import WorkflowReaction

logger = logging.getLogger(__name__)

MAX_LENGTH = 4096


@functools.cache
def shared_client() -> TelegramClient | None:
    """One client for every run: the engine builds a new reaction for each run."""
    return client_from_env()


class SendMessageConfig(BaseModel):
    chat_id: int
    text: str | None = Field(default=None, min_length=1)


def split_text(text: str) -> list[str]:
    return [text[i : i + MAX_LENGTH] for i in range(0, len(text), MAX_LENGTH)] or [""]


def text_to_send(data: Any | None, text: str | None) -> str:
    if text is not None:
        return text
    if isinstance(data, str) and data:
        return data
    if isinstance(data, dict) and data.get("text") not in (None, ""):
        return str(data["text"])
    raise ValueError("telegram.send_message has no text: set 'text' in its config or its input")


class SendMessage(WorkflowReaction[SendMessageConfig]):
    name = "Send message"
    description = "Sends a text to a Telegram chat through the AREA bot."

    def __init__(self, client_factory: Callable[[], TelegramClient | None] | None = None) -> None:
        super().__init__()
        # Looked up when built, not when defined, so a test can replace the shared client.
        self._client_factory = client_factory or shared_client
        self._config: SendMessageConfig | None = None

    def set_config(self, config: SendMessageConfig) -> None:
        self._config = config

    def execute(self, data: Any | None) -> Any | None:
        if self._config is None:
            raise RuntimeError("telegram.send_message runs without a config")
        chat_id = self._config.chat_id
        text = text_to_send(data, self._config.text)
        client = self._client_factory()
        if client is None:
            raise RuntimeError("TELEGRAM_BOT_TOKEN is not set")

        message_id = 0
        try:
            for part in split_text(text):
                message_id = client.send_message(chat_id, part)
        except BotBlocked:
            # No retry: the user has to unblock the bot. Marking the link inactive and telling
            # the user in AREA comes with chat linking (#54).
            logger.warning("Telegram chat %s blocked the bot", chat_id)
            raise
        return {"message_id": message_id}

    @classmethod
    def config_type(cls) -> type[SendMessageConfig]:
        return SendMessageConfig

    @classmethod
    def published_keys(cls) -> frozenset[str]:
        return frozenset({"message_id"})
