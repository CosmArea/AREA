"""REAction "Send message": sends text to the Telegram chat of the workflow's owner.

The chat is the one they linked to their account (link.py), never a chat named in the workflow.

Node config:
- text (optional): the text to send. Without it, the node's input is sent: a string, or the
  "text" key of an object (e.g. the output of "Message received"). An empty text is refused, since
  Telegram rejects it.

Rule for long texts: Telegram accepts 4096 characters per message, so a longer text is split
into 4096-character parts, sent in order. The published message_id is the last part's.

Published key: message_id.
"""

import functools
from collections.abc import Callable
from typing import Any

from pydantic import BaseModel, Field

from src.oauth import credentials
from src.services.telegram.client import BotBlocked, TelegramClient, client_from_env
from src.workflows.reaction import WorkflowReaction

MAX_LENGTH = 4096


@functools.cache
def shared_client() -> TelegramClient | None:
    """One client for every run: the engine builds a new reaction for each run."""
    return client_from_env()


class SendMessageConfig(BaseModel):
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
    description = "Sends you a text on Telegram, from the AREA bot."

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
        text = text_to_send(data, self._config.text)
        client = self._client_factory()
        if client is None:
            raise RuntimeError("TELEGRAM_BOT_TOKEN is not set")
        chat_id = int(credentials.token("telegram", "Telegram"))

        message_id = 0
        try:
            for part in split_text(text):
                message_id = client.send_message(chat_id, part)
        except BotBlocked:
            # No retry: the runner asks the user to connect Telegram again, which unblocks the bot.
            raise credentials.TokenRefusedError(
                "telegram", "the AREA bot is blocked on Telegram: connect Telegram again"
            ) from None
        return {"message_id": message_id}

    @classmethod
    def config_type(cls) -> type[SendMessageConfig]:
        return SendMessageConfig

    @classmethod
    def published_keys(cls) -> frozenset[str]:
        return frozenset({"message_id"})
