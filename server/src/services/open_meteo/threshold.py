"""Action "Temperature threshold": starts a workflow when the temperature crosses a limit.

It fires once per crossing, then again only after the temperature came back to the other side. The
first reading only tells on which side we are, so neither saving a workflow nor restarting the
server fires it.
"""

import time
from collections.abc import Callable
from typing import Any, Literal

from src.workflows.event import WorkflowEvent

from . import client as api

# Open-Meteo updates the current weather every 15 minutes, and the runner polls every few seconds.
CHECK_SECONDS = 15 * 60
RETRY_SECONDS = 60


class TemperatureThresholdConfig(api.Place):
    direction: Literal["above", "below"]
    threshold: float


class TemperatureThreshold(WorkflowEvent[TemperatureThresholdConfig]):
    name = "Temperature threshold"
    description = "Starts the workflow when the temperature of a place goes above or below a limit."

    def __init__(self, now: Callable[[], float] = time.monotonic) -> None:
        super().__init__()
        self._now = now
        self._config: TemperatureThresholdConfig | None = None
        self._next_check = now()
        self._was_beyond: bool | None = None
        self._reading: api.Current | None = None

    def set_config(self, config: TemperatureThresholdConfig) -> None:
        self._config = config

    def poll(self) -> bool:
        if self._config is None or self._now() < self._next_check:
            return False
        self._next_check = self._now() + RETRY_SECONDS  # kept if the call fails
        self._reading = api.client.current(self._config)
        self._next_check = self._now() + CHECK_SECONDS

        temperature, threshold = self._reading.temperature_2m, self._config.threshold
        above = self._config.direction == "above"
        beyond = temperature > threshold if above else temperature < threshold
        crossed = beyond and self._was_beyond is False
        self._was_beyond = beyond
        return crossed

    def fetch_content(self) -> dict[str, Any] | None:
        if self._config is None or self._reading is None:
            return None
        return {
            "temperature": self._reading.temperature_2m,
            "threshold": self._config.threshold,
            "direction": self._config.direction,
            "measured_at": self._reading.time,
        }

    @classmethod
    def config_type(cls) -> type[TemperatureThresholdConfig]:
        return TemperatureThresholdConfig

    @classmethod
    def published_keys(cls) -> frozenset[str]:
        return frozenset({"temperature", "threshold", "direction", "measured_at"})
