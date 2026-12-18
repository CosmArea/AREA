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


def test_fires_once_per_interval(fake_clock: FakeClock) -> None:
    event = make(5, "minutes")
    fake_clock.advance(minutes=5)
    assert event.poll()
    content = event.fetch_content()
    assert content["fired_at"] == "2026-12-21T08:05:00+00:00"
    assert content["interval_seconds"] == 300
    assert not event.poll()
    fake_clock.advance(minutes=5)
    assert event.poll()


def test_missed_ticks_fire_once_not_in_a_burst(fake_clock: FakeClock) -> None:
    event = make(1, "hours")
    fake_clock.advance(hours=5, minutes=30)
    assert event.poll()
    event.fetch_content()
    assert not event.poll()
    fake_clock.advance(minutes=30)
    assert event.poll()


@pytest.mark.parametrize(
    "config", [{"every": 0, "unit": "minutes"}, {"every": 5, "unit": "days"}, {"unit": "hours"}]
)
def test_rejects_invalid_config(config: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        EveryIntervalConfig.model_validate(config)


def test_load_registers_both_actions() -> None:
    events: dict[str, type] = {}
    load(events, {})
    assert set(events) == {"timer.every_interval", "timer.daily_at"}
