from typing import Any

import httpx
import pytest
from pydantic import ValidationError

from src.services.open_meteo.client import OpenMeteoError
from src.services.open_meteo.threshold import (
    CHECK_SECONDS,
    RETRY_SECONDS,
    TemperatureThreshold,
    TemperatureThresholdConfig,
)

from .conftest import FakeOpenMeteo

CONFIG = {"latitude": 48.58, "longitude": 7.75, "direction": "below", "threshold": 0}


class Clock:
    def __init__(self) -> None:
        self.seconds = 0.0

    def __call__(self) -> float:
        return self.seconds


def make(clock: Clock, **config: Any) -> TemperatureThreshold:
    event = TemperatureThreshold(clock)
    event.set_config(TemperatureThresholdConfig.model_validate(CONFIG | config))
    return event


def polls(event: TemperatureThreshold, clock: Clock, count: int) -> list[bool]:
    """Polls once per new reading of the weather."""
    fired = []
    for _ in range(count):
        fired.append(event.poll())
        clock.seconds += CHECK_SECONDS
    return fired


def test_fires_once_per_crossing(open_meteo: FakeOpenMeteo) -> None:
    clock = Clock()
    open_meteo.temperatures = [3, -1, -2, 0, -0.5]
    assert polls(make(clock), clock, 5) == [False, True, False, False, True]


def test_above_fires_in_the_other_direction(open_meteo: FakeOpenMeteo) -> None:
    clock = Clock()
    open_meteo.temperatures = [29, 30, 30.1]
    assert polls(make(clock, direction="above", threshold=30), clock, 3) == [False, False, True]


def test_the_first_reading_never_fires(open_meteo: FakeOpenMeteo) -> None:
    open_meteo.temperatures = [-5]
    assert make(Clock()).poll() is False


def test_publishes_the_reading_with_the_keys_it_declares(open_meteo: FakeOpenMeteo) -> None:
    clock = Clock()
    open_meteo.temperatures = [3, -1]
    event = make(clock)
    polls(event, clock, 2)

    content = event.fetch_content()
    assert content == {
        "temperature": -1,
        "threshold": 0,
        "direction": "below",
        "measured_at": "2026-12-21T09:00",
    }
    assert content.keys() == TemperatureThreshold.published_keys()


def test_calls_the_api_once_per_update_of_the_weather(open_meteo: FakeOpenMeteo) -> None:
    clock = Clock()
    open_meteo.temperatures = [3, 2]
    event = make(clock)
    for _ in range(CHECK_SECONDS // 5):
        event.poll()
        clock.seconds += 5
    assert len(open_meteo.queries) == 1

    event.poll()
    assert len(open_meteo.queries) == 2


def test_a_failed_call_is_tried_again_a_minute_later(open_meteo: FakeOpenMeteo) -> None:
    clock = Clock()
    open_meteo.temperatures = [3, -1]
    event = make(clock)
    event.poll()
    clock.seconds += CHECK_SECONDS

    open_meteo.failure = httpx.Response(503, json={})
    with pytest.raises(OpenMeteoError):
        event.poll()
    assert event.poll() is False  # no call before the delay

    open_meteo.failure = None
    clock.seconds += RETRY_SECONDS
    assert event.poll() is True  # the crossing is not lost
    assert len(open_meteo.queries) == 3


@pytest.mark.parametrize(
    "config", [{"latitude": 91}, {"longitude": -181}, {"direction": "near"}, {"threshold": "cold"}]
)
def test_invalid_configs_are_refused(config: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        TemperatureThresholdConfig.model_validate(CONFIG | config)
