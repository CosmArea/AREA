##
## EPITECH PROJECT, 2026
## CosmArea - services.timer module
## File description:
## Action: every day at HH:MM
##

import datetime as dt
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, field_validator

from src.workflows.event import WorkflowEvent

from . import clock

__all__ = ["DailyAtConfig", "DailyAtEvent"]


class DailyAtConfig(BaseModel):
    time: dt.time
    timezone: str = "UTC"

    @field_validator("timezone")
    @classmethod
    def known_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError) as error:
            raise ValueError(f"unknown timezone: {value}") from error
        return value
