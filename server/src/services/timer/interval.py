##
## EPITECH PROJECT, 2026
## CosmArea - services.timer module
## File description:
## Action: every X minutes or hours
##

from datetime import datetime, timedelta
from typing import Any, Literal

from pydantic import BaseModel, Field

from src.workflows.event import WorkflowEvent

from . import clock

__all__ = ["EveryIntervalConfig", "EveryIntervalEvent"]


class EveryIntervalConfig(BaseModel):
    every: int = Field(ge=1, le=10_000)
    unit: Literal["minutes", "hours"]
