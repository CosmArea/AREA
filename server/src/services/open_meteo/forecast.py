"""REAction "Weather forecast": publishes the forecast of a place for today or tomorrow.

Its `text` key is a ready-made sentence, so a message reaction can follow it with no transform.
"""

from typing import Any, Literal

from src.workflows.reaction import WorkflowReaction

from . import client as api


class WeatherForecastConfig(api.Place):
    day: Literal["today", "tomorrow"] = "today"
