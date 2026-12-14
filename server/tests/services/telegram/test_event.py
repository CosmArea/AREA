from typing import Any

import pytest

from src.services.telegram.broker import Broker
from src.services.telegram.event import MessageReceived, matches
from tests.services.telegram.fake_api import message


def msg(update_id: int, chat_id: int, text: str) -> dict[str, Any]:
    result: dict[str, Any] = message(update_id, chat_id, text)["message"]
    return result


def test_each_message_triggers_once_with_its_published_keys() -> None:
    broker = Broker()
    event = MessageReceived(broker)
    config = {"chat_id": 7}

    assert event.poll(config) is False  # first poll subscribes
    broker.publish(msg(1, 7, "hello"))

    assert event.poll(config) is True
    assert event.fetch_content(config) == {
        "text": "hello",
        "chat_id": 7,
        "message_id": 10,
        "date": 1_765_700_001,
    }
    assert event.poll(config) is False
    assert event.fetch_content(config) is None


def test_other_chats_do_not_trigger() -> None:
    broker = Broker()
    event = MessageReceived(broker)
    event.poll({"chat_id": 7})

    assert broker.publish(msg(1, 8, "hello")) is False  # nobody listens to chat 8
    assert event.poll({"chat_id": 7}) is False


def test_the_filter_skips_messages_that_do_not_match() -> None:
    broker = Broker()
    event = MessageReceived(broker)
    config = {"chat_id": 7, "filter": "/deploy"}
    event.poll(config)

    broker.publish(msg(1, 7, "just chatting"))
    broker.publish(msg(2, 7, "/deploy main"))

    assert event.poll(config) is True
    assert event.fetch_content(config)["text"] == "/deploy main"  # type: ignore[index]
    assert event.poll(config) is False


@pytest.mark.parametrize(
    ("text", "filter_", "expected"),
    [
        ("anything", "", True),
        ("/deploy now", "/deploy", True),
        ("/Deploy@AreaBot now", "/deploy", True),
        ("/deployment", "/deploy", False),
        ("please deploy", "/deploy", False),
        ("Release is READY", "ready", True),
        ("not yet", "ready", False),
        ("", "/deploy", False),
    ],
)
def test_matches(text: str, filter_: str, expected: bool) -> None:
    assert matches(text, filter_) is expected


def test_chat_id_is_required() -> None:
    with pytest.raises(ValueError, match="chat_id"):
        MessageReceived(Broker()).poll({})
