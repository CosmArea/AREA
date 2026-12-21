"""Open-Meteo service: weather data, with no account nor key."""

from typing import Any

from src.services.info import ServiceInfo
from src.workflows.event import WorkflowEvent
from src.workflows.reaction import WorkflowReaction

from .forecast import WeatherForecast
from .threshold import TemperatureThreshold

__all__ = ["INFO", "load"]


INFO = ServiceInfo(
    slug="open_meteo",
    name="Open-Meteo",
    description="Weather forecasts and temperatures, with no account needed.",
    color="#2F6B4F",
    icon="weather-partly-cloudy",
)


def load(
    workflow_events: dict[str, type[WorkflowEvent[Any]]],
    workflow_reactions: dict[str, type[WorkflowReaction[Any]]],
) -> None:
    workflow_events["open_meteo.temperature_threshold"] = TemperatureThreshold
    workflow_reactions["open_meteo.weather_forecast"] = WeatherForecast
