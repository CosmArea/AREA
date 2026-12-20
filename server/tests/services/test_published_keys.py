"""The keys a service declares are the ones it really publishes."""

from typing import Any

import pytest

from src.services.builtin.events import TimeIntervalElapsedEvent
from src.services.telegram.event import MessageReceived
from src.services.timer.daily import DailyAtEvent
from src.services.timer.interval import EveryIntervalEvent
from src.workflows.event import WorkflowEvent

from .telegram.fake_api import message


@pytest.mark.parametrize(
    ("event_type", "config"),
    [
        (TimeIntervalElapsedEvent, {"interval_sec": 1}),
        (DailyAtEvent, {"time": "09:30"}),
        (EveryIntervalEvent, {"every": 1, "unit": "minutes"}),
    ],
)
def test_clock_events_publish_the_keys_they_declare(
    event_type: type[WorkflowEvent[Any]], config: dict[str, Any]
) -> None:
    event = event_type()
    event.set_config(event.config_type()(**config))
    content = event.fetch_content()
    assert content is not None
    assert content.keys() == event_type.published_keys()


def test_telegram_publishes_the_keys_it_declares() -> None:
    event = MessageReceived()
    event._pending = message(1, 7, "hello")["message"]
    content = event.fetch_content()
    assert content is not None
    assert content.keys() == MessageReceived.published_keys()
