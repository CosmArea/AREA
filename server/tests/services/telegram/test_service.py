"""The Telegram types registered through load, run by the real engine end to end."""

from typing import Any

import pytest

from src import services
from src.oauth import credentials
from src.services import telegram
from src.services.telegram import reaction
from src.services.telegram.broker import broker
from src.workflows import Workflow
from src.workflows.event import WORKFLOW_EVENTS
from src.workflows.reaction import WORKFLOW_REACTIONS
from tests.services.telegram.fake_api import FakeBotApi, message, ok

ECHO = {
    "workflow": {},
    "nodes": [
        {
            "id": "start",
            "type": "control",
            "control": "start",
            "event-type": telegram.EVENT_TYPE,
            "config": {"filter": "/echo"},
            "next": "reply",
        },
        {
            "id": "reply",
            "type": "transform",
            "transform": "{'text': 'You said: ' & input.text}",
            "next": "send",
        },
        {
            "id": "send",
            "type": "reaction",
            "reaction-type": telegram.REACTION_TYPE,
            "next": "end",
        },
        {"id": "end", "type": "control", "control": "end"},
    ],
}


def test_load_registers_both_types() -> None:
    events: dict[str, Any] = {}
    reactions: dict[str, Any] = {}
    telegram.load(events, reactions)

    assert events.keys() == {"telegram.message_received"}
    assert reactions.keys() == {"telegram.send_message"}


def test_the_server_registers_telegram() -> None:
    events: dict[str, Any] = {}
    reactions: dict[str, Any] = {}
    services.load_all(events, reactions)

    assert telegram.EVENT_TYPE in events
    assert telegram.REACTION_TYPE in reactions


def test_an_echo_workflow_replies_through_the_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    events: dict[str, Any] = {}
    reactions: dict[str, Any] = {}
    telegram.load(events, reactions)
    for name, event in events.items():
        monkeypatch.setitem(WORKFLOW_EVENTS, name, event)
    for name, react in reactions.items():
        monkeypatch.setitem(WORKFLOW_REACTIONS, name, react)
    api = FakeBotApi(lambda method, params: ok({"message_id": 42}))
    monkeypatch.setattr(reaction, "shared_client", api.client)

    with credentials.owner_tokens({"telegram": "7"}):
        workflow = Workflow.from_data(ECHO)
        assert workflow.poll_start() is None

        broker.publish(message(1, 7, "just chatting")["message"])
        broker.publish(message(2, 7, "/echo hi")["message"])
        assert workflow.poll_start() is workflow

        assert workflow.execute() == {"message_id": 42}
    assert api.calls == [("sendMessage", {"chat_id": 7, "text": "You said: /echo hi"})]
