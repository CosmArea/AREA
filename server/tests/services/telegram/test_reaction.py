import pytest

from src.services.telegram.client import BotBlocked
from src.services.telegram.reaction import MAX_LENGTH, SendMessage, split_text
from tests.services.telegram.fake_api import FakeBotApi, error, ok


def test_sends_the_config_text() -> None:
    api = FakeBotApi(lambda method, params: ok({"message_id": 9}))
    reaction = SendMessage(api.client)

    assert reaction.execute(None, {"chat_id": 7, "text": "hello"}) == {"message_id": 9}
    assert api.calls == [("sendMessage", {"chat_id": 7, "text": "hello"})]


@pytest.mark.parametrize("data", ["from input", {"text": "from input", "chat_id": 1}])
def test_sends_the_input_without_config_text(data: object) -> None:
    api = FakeBotApi(lambda method, params: ok({"message_id": 9}))

    SendMessage(api.client).execute(data, {"chat_id": 7})
    assert api.calls[0][1]["text"] == "from input"


def test_long_text_is_split_in_order_and_returns_the_last_id() -> None:
    ids = iter(range(1, 10))
    api = FakeBotApi(lambda method, params: ok({"message_id": next(ids)}))
    text = "a" * MAX_LENGTH + "b" * MAX_LENGTH + "c"

    assert SendMessage(api.client).execute(text, {"chat_id": 7}) == {"message_id": 3}
    assert [params["text"] for _, params in api.calls] == ["a" * MAX_LENGTH, "b" * MAX_LENGTH, "c"]


def test_split_text_keeps_short_texts_whole() -> None:
    assert split_text("hi") == ["hi"]
    assert split_text("x" * MAX_LENGTH) == ["x" * MAX_LENGTH]


def test_blocked_bot_is_not_retried() -> None:
    api = FakeBotApi(lambda method, params: error(403, "Forbidden: bot was blocked by the user"))

    with pytest.raises(BotBlocked):
        SendMessage(api.client).execute("hi", {"chat_id": 7})
    assert len(api.calls) == 1


def test_missing_chat_id_or_text_is_refused() -> None:
    reaction = SendMessage(lambda: None)

    with pytest.raises(ValueError, match="chat_id"):
        reaction.execute("hi", {})
    with pytest.raises(ValueError, match="text"):
        reaction.execute({"other": 1}, {"chat_id": 7})
