"""REAction "Weather forecast": publishes the forecast of a place for today or tomorrow.

Its `text` key is a ready-made sentence, so a message reaction can follow it with no transform.
"""

from typing import Any, Literal

from src.workflows.reaction import WorkflowReaction

from . import client as api


class WeatherForecastConfig(api.Place):
    day: Literal["today", "tomorrow"] = "today"


class WeatherForecast(WorkflowReaction[WeatherForecastConfig]):
    name = "Weather forecast"
    description = "Gives the forecast of a place for today or tomorrow, with a ready-made sentence."

    def __init__(self) -> None:
        super().__init__()
        self._config: WeatherForecastConfig | None = None

    def set_config(self, config: WeatherForecastConfig) -> None:
        self._config = config

    def execute(self, data: Any | None) -> dict[str, Any]:
        if self._config is None:
            raise RuntimeError("open_meteo.weather_forecast runs without a config")
        day = 0 if self._config.day == "today" else 1
        daily = api.client.daily(self._config, days=day + 1)
        try:
            date = daily.time[day]
            low, high = daily.temperature_2m_min[day], daily.temperature_2m_max[day]
            rain = daily.precipitation_probability_max[day]
        except IndexError:
            raise api.OpenMeteoError(f"Open-Meteo has no forecast for {self._config.day}") from None

        text = f"Weather on {date}: {low:g} to {high:g} °C"
        if rain is not None:
            text += f", {rain}% chance of rain"
        return {
            "date": date,
            "temperature_min": low,
            "temperature_max": high,
            "rain_probability": rain,
            "text": text,
        }

    @classmethod
    def config_type(cls) -> type[WeatherForecastConfig]:
        return WeatherForecastConfig

    @classmethod
    def published_keys(cls) -> frozenset[str]:
        return frozenset({"date", "temperature_min", "temperature_max", "rain_probability", "text"})
