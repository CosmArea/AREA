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
