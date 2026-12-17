"""The Telegram types registered through load, run by the real engine end to end."""

from typing import Any

import pytest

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
            "config": {"chat_id": 7, "filter": "/echo"},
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
            "config": {"chat_id": 7},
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
