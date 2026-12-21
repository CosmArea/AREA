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


class DailyAtEvent(WorkflowEvent[DailyAtConfig]):
    """Fires once per local day, at the first poll at or after the configured time."""

    name = "Every day at"
    description = "Starts the workflow every day at the given time, in the given time zone."

    def __init__(self) -> None:
        super().__init__()
        self.at = dt.time(0, 0)
        self.zone = ZoneInfo("UTC")
        self.last_fired: dt.date | None = None

    def set_config(self, config: DailyAtConfig) -> None:
        self.at = config.time.replace(second=0, microsecond=0, tzinfo=None)
        self.zone = ZoneInfo(config.timezone)
        local = clock.now().astimezone(self.zone)
        # Today's time already passed when the workflow is set up: first run is tomorrow.
        self.last_fired = local.date() if local.time() >= self.at else None

    def poll(self) -> bool:
        local = clock.now().astimezone(self.zone)
        return local.date() != self.last_fired and local.time() >= self.at

    def fetch_content(self) -> dict[str, Any]:
        local = clock.now().astimezone(self.zone)
        self.last_fired = local.date()
        return {
            "fired_at": local.isoformat(),
            "date": local.date().isoformat(),
            "time": self.at.strftime("%H:%M"),
            "timezone": str(self.zone),
        }

    @classmethod
    def config_type(cls) -> type[DailyAtConfig]:
        return DailyAtConfig

    @classmethod
    def published_keys(cls) -> frozenset[str]:
        return frozenset({"fired_at", "date", "time", "timezone"})
