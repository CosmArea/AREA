"""The polling worker handles each message exactly once, across restarts."""

from typing import Any

import pytest

from src.services.telegram.broker import Broker
from src.services.telegram.event import MessageReceived
from src.services.telegram.worker import TelegramPoller
from tests.services.telegram.fake_api import FakeBotApi, message, ok


class MemoryOffsetStore:
    def __init__(self) -> None:
        self.offset: int | None = None

    async def load(self) -> int | None:
        return self.offset

    async def save(self, offset: int) -> None:
        self.offset = offset


class FakeTelegramServer:
    """Keeps updates until an offset confirms them, like Telegram does."""

    def __init__(self) -> None:
        self.updates: list[dict[str, Any]] = []
        self.api = FakeBotApi(self._handle)

    def _handle(self, method: str, params: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        offset = params.get("offset") or 0
        self.updates = [u for u in self.updates if u["update_id"] >= offset]
        return ok(list(self.updates))


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def drain(event: MessageReceived, config: dict[str, Any]) -> list[str]:
    texts = []
    while event.poll(config):
        texts.append(event.fetch_content(config)["text"])  # type: ignore[index]
    return texts


@pytest.mark.anyio
async def test_restart_neither_replays_nor_loses_messages() -> None:
    server = FakeTelegramServer()
    store = MemoryOffsetStore()
    broker = Broker()
    event = MessageReceived(broker)
    config = {"chat_id": 7}
    event.poll(config)  # the workflow listens to chat 7

    server.updates = [message(1, 7, "one")]
    await TelegramPoller(server.api.client(), broker, store, poll_timeout=0).run_once()
    assert drain(event, config) == ["one"]
    assert store.offset == 2

    # Worker stopped: three messages arrive meanwhile, then a new worker starts.
    server.updates += [message(2, 7, "two"), message(3, 7, "three"), message(4, 7, "four")]
    restarted = TelegramPoller(server.api.client(), broker, store, poll_timeout=0)
    assert await restarted.run_once() == 3
    assert await restarted.run_once() == 0

    assert drain(event, config) == ["two", "three", "four"]
    assert store.offset == 5
    assert [params.get("offset") for _, params in server.api.calls] == [None, 2, 5]


@pytest.mark.anyio
async def test_unlinked_chats_are_logged_without_their_text(
    caplog: pytest.LogCaptureFixture,
) -> None:
    server = FakeTelegramServer()
    server.updates = [message(1, 99, "secret text")]
    store = MemoryOffsetStore()

    with caplog.at_level("INFO"):
        await TelegramPoller(server.api.client(), Broker(), store, poll_timeout=0).run_once()

    assert "unlinked chat 99" in caplog.text
    assert "secret text" not in caplog.text
    assert store.offset == 2
