import logging
from typing import Any

import pytest

from src.services.telegram.client import (
    MAX_RETRIES,
    BotBlocked,
    ChatNotFound,
    RateLimited,
    TelegramError,
)
from tests.services.telegram.fake_api import TOKEN, FakeBotApi, error, ok


def test_send_message_sends_plain_text_and_returns_the_id() -> None:
    api = FakeBotApi(lambda method, params: ok({"message_id": 42}))

    assert api.client().send_message(7, "*not markdown*") == 42
    assert api.calls == [("sendMessage", {"chat_id": 7, "text": "*not markdown*"})]


def test_get_updates_passes_the_offset() -> None:
    api = FakeBotApi(lambda method, params: ok([]))

    assert api.client().get_updates(offset=5, timeout=0) == []
    assert api.calls[0][1]["offset"] == 5


def test_the_bot_name_is_asked_once() -> None:
    api = FakeBotApi(lambda method, params: ok({"id": 1, "username": "AreaBot"}))
    client = api.client()

    assert (client.username(), client.username()) == ("AreaBot", "AreaBot")
    assert [method for method, _ in api.calls] == ["getMe"]


def test_429_waits_retry_after_then_succeeds() -> None:
    answers = [
        error(429, "Too Many Requests", parameters={"retry_after": 3}),
        ok({"message_id": 1}),
    ]
    api = FakeBotApi(lambda method, params: answers.pop(0))

    assert api.client().send_message(7, "hi") == 1
    assert api.sleeps == [3]


def test_429_gives_up_after_the_retries() -> None:
    api = FakeBotApi(lambda method, params: error(429, "Too Many Requests"))

    with pytest.raises(RateLimited):
        api.client().send_message(7, "hi")
    assert len(api.calls) == MAX_RETRIES + 1


@pytest.mark.parametrize(
    ("code", "exception"),
    [(403, BotBlocked), (400, ChatNotFound), (500, TelegramError)],
)
def test_errors_are_mapped(code: int, exception: type[TelegramError]) -> None:
    api = FakeBotApi(lambda method, params: error(code, "nope"))

    with pytest.raises(exception):
        api.client().send_message(7, "hi")


def test_the_token_never_appears_in_errors_or_logs(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)

    def echo_token(method: str, params: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        return error(400, f"bad request for bot{TOKEN}")

    with pytest.raises(ChatNotFound) as info:
        FakeBotApi(echo_token).client().send_message(7, "hi")

    assert TOKEN not in str(info.value)
    assert TOKEN not in caplog.text
