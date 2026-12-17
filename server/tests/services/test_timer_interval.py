"""Timer Action: every X minutes or hours."""

import pytest
from pydantic import ValidationError

from src.services.timer import EveryIntervalEvent, load
from src.services.timer.interval import EveryIntervalConfig

from .conftest import FakeClock


def make(every: int, unit: str) -> EveryIntervalEvent:
    event = EveryIntervalEvent()
    event.set_config(EveryIntervalConfig.model_validate({"every": every, "unit": unit}))
    return event


def test_does_not_fire_before_the_interval(fake_clock: FakeClock) -> None:
    event = make(5, "minutes")
    fake_clock.advance(minutes=4, seconds=59)
    assert not event.poll()
