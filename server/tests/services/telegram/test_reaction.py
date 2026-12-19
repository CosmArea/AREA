from collections.abc import Callable

import pytest
from pydantic import ValidationError

from src.services.telegram.client import BotBlocked, TelegramClient
from src.services.telegram.reaction import MAX_LENGTH, SendMessage, SendMessageConfig, split_text
from tests.services.telegram.fake_api import FakeBotApi, error, ok


def sender(
    client: Callable[[], TelegramClient | None], chat_id: int = 7, text: str | None = None
) -> SendMessage:
    """The reaction of one node, configured as the engine does before running it."""
    reaction = SendMessage(client)
    reaction.set_config(SendMessageConfig(chat_id=chat_id, text=text))
    return reaction


def test_sends_the_config_text() -> None:
    api = FakeBotApi(lambda method, params: ok({"message_id": 9}))

    assert sender(api.client, text="hello").execute(None) == {"message_id": 9}
    assert api.calls == [("sendMessage", {"chat_id": 7, "text": "hello"})]


@pytest.mark.parametrize("data", ["from input", {"text": "from input", "chat_id": 1}])
def test_sends_the_input_without_config_text(data: object) -> None:
    api = FakeBotApi(lambda method, params: ok({"message_id": 9}))

    sender(api.client).execute(data)
    assert api.calls[0][1]["text"] == "from input"


def test_long_text_is_split_in_order_and_returns_the_last_id() -> None:
    ids = iter(range(1, 10))
    api = FakeBotApi(lambda method, params: ok({"message_id": next(ids)}))
    text = "a" * MAX_LENGTH + "b" * MAX_LENGTH + "c"

    assert sender(api.client).execute(text) == {"message_id": 3}
    assert [params["text"] for _, params in api.calls] == ["a" * MAX_LENGTH, "b" * MAX_LENGTH, "c"]


def test_split_text_keeps_short_texts_whole() -> None:
    assert split_text("hi") == ["hi"]
    assert split_text("x" * MAX_LENGTH) == ["x" * MAX_LENGTH]


def test_blocked_bot_is_not_retried() -> None:
    api = FakeBotApi(lambda method, params: error(403, "Forbidden: bot was blocked by the user"))

    with pytest.raises(BotBlocked):
        sender(api.client).execute("hi")
    assert len(api.calls) == 1


def test_missing_chat_id_or_text_is_refused() -> None:
    with pytest.raises(ValidationError, match="chat_id"):
        SendMessageConfig.model_validate({})
    with pytest.raises(ValueError, match="text"):
        sender(lambda: None).execute({"other": 1})


def test_empty_text_is_refused_before_calling_telegram() -> None:
    with pytest.raises(ValidationError, match="text"):
        SendMessageConfig(chat_id=7, text="")
    api = FakeBotApi(lambda method, params: ok({"message_id": 9}))
    for data in ("", {"text": ""}):
        with pytest.raises(ValueError, match="text"):
            sender(api.client).execute(data)
    assert api.calls == []


def test_no_token_fails_the_run() -> None:
    with pytest.raises(RuntimeError, match="TELEGRAM_BOT_TOKEN"):
        sender(lambda: None).execute("hi")
