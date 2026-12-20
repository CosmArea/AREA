import gc
from typing import Any

import pytest
from pydantic import ValidationError

from src.services.telegram.broker import Broker
from src.services.telegram.event import MessageReceived, MessageReceivedConfig, matches
from tests.services.telegram.fake_api import message


def msg(update_id: int, chat_id: int, text: str) -> dict[str, Any]:
    result: dict[str, Any] = message(update_id, chat_id, text)["message"]
    return result


def listening(broker: Broker, chat_id: int, filter_: str = "") -> MessageReceived:
    """The event of one workflow, configured as the engine does when it loads the workflow."""
    event = MessageReceived(broker)
    event.set_config(MessageReceivedConfig(chat_id=chat_id, filter=filter_))
    return event


def test_each_message_triggers_once_with_its_published_keys() -> None:
    broker = Broker()
    event = listening(broker, 7)
    broker.publish(msg(1, 7, "hello"))

    assert event.poll() is True
    assert event.fetch_content() == {
        "text": "hello",
        "chat_id": 7,
        "message_id": 10,
        "date": 1_765_700_001,
    }
    assert event.poll() is False
    assert event.fetch_content() is None


def test_other_chats_do_not_trigger() -> None:
    broker = Broker()
    event = listening(broker, 7)

    assert broker.publish(msg(1, 8, "hello")) is False  # nobody listens to chat 8
    assert event.poll() is False


def test_the_filter_skips_messages_that_do_not_match() -> None:
    broker = Broker()
    event = listening(broker, 7, "/deploy")

    broker.publish(msg(1, 7, "just chatting"))
    broker.publish(msg(2, 7, "/deploy main"))

    assert event.poll() is True
    assert event.fetch_content()["text"] == "/deploy main"  # type: ignore[index]
    assert event.poll() is False


def test_messages_without_text_are_ignored() -> None:
    broker = Broker()
    event = listening(broker, 7)
    photo = msg(1, 7, "")
    del photo["text"]
    broker.publish(photo)

    assert event.poll() is False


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
    with pytest.raises(ValidationError, match="chat_id"):
        MessageReceivedConfig.model_validate({})


def test_a_dropped_event_stops_listening() -> None:
    broker = Broker()
    event = listening(broker, 7)
    assert broker.publish(msg(1, 7, "hello")) is True

    del event
    gc.collect()
    assert broker.publish(msg(2, 7, "hello again")) is False


def test_the_event_key_is_the_chat_and_message_ids() -> None:
    broker = Broker()
    event = listening(broker, 7)
    assert event.event_key() is None
    broker.publish(msg(1, 7, "hello"))

    assert event.poll() is True
    assert event.event_key() == "7:10"
