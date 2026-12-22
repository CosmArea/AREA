"""Small client for the Telegram Bot API, shared by the Telegram action and reaction.

Every request URL contains the bot token, so this module never logs a URL and its errors only
carry the method name and Telegram's own description.
"""

import logging
import os
import time
from collections.abc import Callable
from typing import Any

import httpx

API_URL = "https://api.telegram.org"
MAX_RETRIES = 3

# httpx logs every request URL at INFO level, and ours contain the token.
logging.getLogger("httpx").setLevel(logging.WARNING)


class TelegramError(Exception):
    """A Bot API call failed. The message never contains the token."""

    def __init__(self, method: str, description: str) -> None:
        super().__init__(f"Telegram {method} failed: {description}")
        self.method = method
        self.description = description


class BotBlocked(TelegramError):  # noqa: N818 (named after the Telegram error)
    """403: the user blocked the bot, or the bot was removed from the chat."""


class ChatNotFound(TelegramError):  # noqa: N818
    """400: the chat does not exist, or the request was invalid."""


class RateLimited(TelegramError):  # noqa: N818
    """429: still rate limited after every retry."""


class TelegramClient:
    def __init__(
        self,
        token: str,
        http: httpx.Client | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._token = token
        # The long poll waits up to 30 s on Telegram's side, so the read timeout must be longer.
        self._http = http if http is not None else httpx.Client(timeout=httpx.Timeout(10, read=40))
        self._sleep = sleep
        self._username: str | None = None

    def username(self) -> str:
        """The bot's own @name, asked once."""
        if self._username is None:
            self._username = str(self._call("getMe", {})["username"])
        return self._username

    def get_updates(self, offset: int | None = None, timeout: int = 30) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"timeout": timeout, "allowed_updates": ["message"]}
        if offset is not None:
            params["offset"] = offset
        result: list[dict[str, Any]] = self._call("getUpdates", params)
        return result

    def send_message(self, chat_id: int | str, text: str) -> int:
        # Plain text only: no parse_mode, so the text is never interpreted as markup.
        result = self._call("sendMessage", {"chat_id": chat_id, "text": text})
        return int(result["message_id"])

    def close(self) -> None:
        self._http.close()

    def _call(self, method: str, params: dict[str, Any]) -> Any:
        for _ in range(MAX_RETRIES + 1):
            try:
                response = self._http.post(f"{API_URL}/bot{self._token}/{method}", json=params)
                body = response.json()
            except (httpx.HTTPError, ValueError) as err:
                # The httpx error message contains the URL, so only keep its type.
                raise TelegramError(method, type(err).__name__) from None

            if body.get("ok"):
                return body["result"]

            description = self._redact(str(body.get("description", "unknown error")))
            code = body.get("error_code", response.status_code)
            if code == 429:
                retry_after = int(body.get("parameters", {}).get("retry_after", 1))
                self._sleep(retry_after)
                continue
            if code == 403:
                raise BotBlocked(method, description)
            if code == 400:
                raise ChatNotFound(method, description)
            raise TelegramError(method, description)

        raise RateLimited(method, f"still rate limited after {MAX_RETRIES} retries")

    def _redact(self, text: str) -> str:
        return text.replace(self._token, "<token>")


def client_from_env() -> TelegramClient | None:
    """The client for TELEGRAM_BOT_TOKEN, or None when it is not set (Telegram is then off)."""
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    return TelegramClient(token) if token else None
