"""The polling worker handles each message exactly once, across restarts."""

from typing import Any

import pytest

from src.oauth import credentials
from src.services.telegram.broker import Broker
from src.services.telegram.event import MessageReceived, MessageReceivedConfig
from src.services.telegram.worker import ANSWERS, TelegramPoller
from tests.services.telegram.fake_api import FakeBotApi, error, message, ok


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
        self.answer = ok({"message_id": 1})
        self.api = FakeBotApi(self._handle)

    def _handle(self, method: str, params: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        if method == "sendMessage":
            return self.answer
        offset = params.get("offset") or 0
        self.updates = [u for u in self.updates if u["update_id"] >= offset]
        return ok(list(self.updates))


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def drain(event: MessageReceived) -> list[str]:
    texts = []
    with credentials.owner_tokens({"telegram": "7"}):
        while event.poll():
            texts.append(event.fetch_content()["text"])  # type: ignore[index]
    return texts


@pytest.mark.anyio
async def test_restart_neither_replays_nor_loses_messages() -> None:
    server = FakeTelegramServer()
    store = MemoryOffsetStore()
    broker = Broker()
    event = MessageReceived(broker)
    with credentials.owner_tokens({"telegram": "7"}):
        event.set_config(MessageReceivedConfig())  # the workflow's owner linked chat 7

    server.updates = [message(1, 7, "one")]
    await TelegramPoller(server.api.client(), broker, store, poll_timeout=0).run_once()
    assert drain(event) == ["one"]
    assert store.offset == 2

    # Worker stopped: three messages arrive meanwhile, then a new worker starts.
    server.updates += [message(2, 7, "two"), message(3, 7, "three"), message(4, 7, "four")]
    restarted = TelegramPoller(server.api.client(), broker, store, poll_timeout=0)
    assert await restarted.run_once() == 3
    assert await restarted.run_once() == 0

    assert drain(event) == ["two", "three", "four"]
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


class Links:
    """Knows one valid token, the chats that used it, and those that disconnected."""

    def __init__(self) -> None:
        self.used: list[tuple[str, int]] = []
        self.disconnected: list[int] = []

    async def disconnect(self, chat_id: int) -> None:
        self.disconnected.append(chat_id)

    async def __call__(self, token: str, chat_id: int) -> str | None:
        self.used.append((token, chat_id))
        return "m***@example.com" if token in {"good"} else None


def sent(server: FakeTelegramServer) -> list[tuple[int, str]]:
    return [
        (params["chat_id"], params["text"])
        for method, params in server.api.calls
        if method == "sendMessage"
    ]


@pytest.mark.anyio
async def test_a_link_is_answered_and_never_reaches_workflows_or_logs(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level("DEBUG")
    server, broker, links = FakeTelegramServer(), Broker(), Links()
    queue = broker.subscribe(7)
    server.updates = [
        message(1, 7, "/start good"),
        message(2, 7, "/start old-token", language="fr-FR"),
        message(3, 7, "/start"),  # typed by hand: a message as any other
    ]

    await TelegramPoller(
        server.api.client(), broker, MemoryOffsetStore(), poll_timeout=0, link=links
    ).run_once()

    assert links.used == [("good", 7), ("old-token", 7)]
    assert sent(server) == [
        (7, ANSWERS["en"][0].format(account="m***@example.com")),
        (7, ANSWERS["fr"][1]),
    ]
    assert queue.get_nowait()["text"] == "/start"
    assert queue.empty()
    assert "good" not in caplog.text
    assert "old-token" not in caplog.text


@pytest.mark.anyio
async def test_a_chat_disconnects_itself_and_no_workflow_sees_it() -> None:
    server, broker, links = FakeTelegramServer(), Broker(), Links()
    queue = broker.subscribe(7)
    server.updates = [
        message(1, 7, "/disconnect", language="fr"),
        message(2, 7, "/disconnected?"),  # another word: a message as any other
        message(3, -8, "/disconnect@AreaBot", chat_type="group"),
    ]

    await TelegramPoller(
        server.api.client(),
        broker,
        MemoryOffsetStore(),
        poll_timeout=0,
        link=links,
        disconnect=links.disconnect,
    ).run_once()

    assert links.disconnected == [7]
    assert sent(server) == [(7, ANSWERS["fr"][2])]
    assert queue.get_nowait()["text"] == "/disconnected?"
    assert queue.empty()


@pytest.mark.anyio
async def test_a_group_cannot_be_linked() -> None:
    server, broker, links = FakeTelegramServer(), Broker(), Links()
    queue = broker.subscribe(-7)
    server.updates = [message(1, -7, "/start@AreaBot good", chat_type="group")]

    await TelegramPoller(
        server.api.client(), broker, MemoryOffsetStore(), poll_timeout=0, link=links
    ).run_once()

    assert links.used == []
    assert sent(server) == []
    assert queue.empty()


@pytest.mark.anyio
async def test_a_failed_answer_does_not_replay_the_batch() -> None:
    server, broker, store = FakeTelegramServer(), Broker(), MemoryOffsetStore()
    queue = broker.subscribe(7)
    server.answer = error(403, "Forbidden: bot was blocked by the user")
    server.updates = [message(1, 7, "/start good"), message(2, 7, "hello")]

    await TelegramPoller(
        server.api.client(), broker, store, poll_timeout=0, link=Links()
    ).run_once()

    assert queue.get_nowait()["text"] == "hello"
    assert store.offset == 3
