import gc
from collections.abc import Iterator
from contextlib import AbstractContextManager
from typing import Any

import pytest

from src.oauth import credentials
from src.services.telegram.broker import Broker
from src.services.telegram.event import MessageReceived, MessageReceivedConfig, matches
from tests.services.telegram.fake_api import message


def msg(update_id: int, chat_id: int, text: str) -> dict[str, Any]:
    result: dict[str, Any] = message(update_id, chat_id, text)["message"]
    return result


def listening(broker: Broker, chat_id: int, filter_: str = "") -> MessageReceived:
    """The event of one workflow, loaded as the runner does for an owner who linked this chat."""
    event = MessageReceived(broker)
    with linked(chat_id):
        event.set_config(MessageReceivedConfig(filter=filter_))
    return event


def linked(chat_id: int) -> AbstractContextManager[None]:
    return credentials.owner_tokens({"telegram": str(chat_id)})


@pytest.fixture(autouse=True)
def owner() -> Iterator[None]:
    """The workflow's owner linked chat 7, unless a test says otherwise."""
    with linked(7):
        yield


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


def test_a_chat_named_in_the_workflow_is_ignored() -> None:
    """Workflows saved before chats were linked still load, but only follow their owner's chat."""
    broker = Broker()
    event = MessageReceived(broker)
    event.set_config(MessageReceivedConfig.model_validate({"chat_id": 8}))

    broker.publish(msg(1, 8, "someone else's message"))
    assert event.poll() is False
    with credentials.owner_tokens({}):
        assert event.poll() is False  # the owner linked no chat


def test_the_event_follows_the_chat_linked_now() -> None:
    broker = Broker()
    event = listening(broker, 7)

    with linked(9):  # the owner linked another chat
        assert event.poll() is False
        broker.publish(msg(1, 7, "old chat"))
        broker.publish(msg(2, 9, "new chat"))
        assert event.poll() is True
        assert event.fetch_content()["text"] == "new chat"  # type: ignore[index]

    with credentials.owner_tokens({}):  # then disconnected Telegram
        assert event.poll() is False
        assert broker.publish(msg(3, 9, "too late")) is False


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
