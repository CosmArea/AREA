"""Timer Action: every day at HH:MM."""

import pytest
from pydantic import ValidationError

from src.services.timer import DailyAtEvent
from src.services.timer.daily import DailyAtConfig

from .conftest import FakeClock


def make(at: str, timezone: str = "UTC") -> DailyAtEvent:
    event = DailyAtEvent()
    event.set_config(DailyAtConfig.model_validate({"time": at, "timezone": timezone}))
    return event


def test_fires_at_the_time_then_not_again_that_day(fake_clock: FakeClock) -> None:
    event = make("09:30")
    fake_clock.advance(hours=1, minutes=29)
    assert not event.poll()
    fake_clock.advance(minutes=1)
    assert event.poll()
    content = event.fetch_content()
    assert content == {
        "fired_at": "2026-12-21T09:30:00+00:00",
        "date": "2026-12-21",
        "time": "09:30",
        "timezone": "UTC",
    }
    fake_clock.advance(hours=10)
    assert not event.poll()


def test_fires_again_the_next_day(fake_clock: FakeClock) -> None:
    event = make("09:30")
    fake_clock.advance(hours=2)
    event.fetch_content()
    fake_clock.advance(days=1)
    assert event.poll()


def test_time_already_passed_at_setup_waits_for_tomorrow(fake_clock: FakeClock) -> None:
    event = make("07:00")
    assert not event.poll()
    fake_clock.advance(hours=23)
    assert event.poll()


def test_uses_the_configured_timezone(fake_clock: FakeClock) -> None:
    # 08:00 UTC is 09:00 in Paris (winter)
    event = make("09:15", "Europe/Paris")
    assert not event.poll()
    fake_clock.advance(minutes=15)
    assert event.poll()
    assert event.fetch_content()["fired_at"] == "2026-12-21T09:15:00+01:00"


def test_ignores_an_offset_in_the_time(fake_clock: FakeClock) -> None:
    event = make("09:30+05:00")
    fake_clock.advance(hours=1, minutes=30)
    assert event.poll()


@pytest.mark.parametrize(
    "config",
    [{"time": "25:00"}, {"time": "noon"}, {"time": "09:00", "timezone": "Mars/Base"}, {}],
)
def test_rejects_invalid_config(config: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        DailyAtConfig.model_validate(config)
