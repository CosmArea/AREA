"""A fake Telegram Bot API on httpx.MockTransport: no network, no real token."""

import json
from collections.abc import Callable
from typing import Any

import httpx

from src.services.telegram.client import TelegramClient

TOKEN = "123456:FAKE-token-for-tests"  # noqa: S105 (not a real token)

Handler = Callable[[str, dict[str, Any]], tuple[int, dict[str, Any]]]


class FakeBotApi:
    """Records every call and answers with the handler's (status, body)."""

    def __init__(self, handler: Handler) -> None:
        self.handler = handler
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.sleeps: list[float] = []

    def client(self) -> TelegramClient:
        http = httpx.Client(transport=httpx.MockTransport(self._respond))
        return TelegramClient(TOKEN, http=http, sleep=self.sleeps.append)

    def _respond(self, request: httpx.Request) -> httpx.Response:
        method = request.url.path.rsplit("/", 1)[-1]
        params = json.loads(request.content or b"{}")
        self.calls.append((method, params))
        status, body = self.handler(method, params)
        return httpx.Response(status, json=body)


def ok(result: Any) -> tuple[int, dict[str, Any]]:
    return 200, {"ok": True, "result": result}


def error(code: int, description: str, **extra: Any) -> tuple[int, dict[str, Any]]:
    return code, {"ok": False, "error_code": code, "description": description, **extra}


def message(
    update_id: int, chat_id: int, text: str, chat_type: str = "private", language: str = "en"
) -> dict[str, Any]:
    return {
        "update_id": update_id,
        "message": {
            "message_id": update_id * 10,
            "date": 1_765_700_000 + update_id,
            "from": {"id": chat_id, "language_code": language},
            "chat": {"id": chat_id, "type": chat_type},
            "text": text,
        },
    }
