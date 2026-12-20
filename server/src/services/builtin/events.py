##
## EPITECH PROJECT, 2026
## CosmArea - services.builtin module
## File description:
## actions file
##

from datetime import datetime, timedelta
from typing import Any

from pydantic import BaseModel, Field

from src.workflows.event import *

__all__ = ["TimeIntervalElapsedEvent"]


class TimeIntervalElapsedEventConfig(BaseModel):
    interval_sec: float = Field(gt=0)


class TimeIntervalElapsedEvent(WorkflowEvent[TimeIntervalElapsedEventConfig]):
    name = "Interval elapsed"
    description = "Starts the workflow each time the given number of seconds has passed."

    __slots__ = {"interval_sec", "latest_execution"}

    def __init__(self) -> None:
        super().__init__()
        self.interval_sec = timedelta(seconds=0.0)
        self.latest_execution = datetime.now()

    def poll(self) -> bool:
        return datetime.now() - self.latest_execution >= self.interval_sec

    def fetch_content(self) -> Any | None:
        self.latest_execution = datetime.now()
        return {
            "event_time": self.latest_execution.timestamp(),
            "interval_sec": self.interval_sec.total_seconds(),
        }

    def set_config(self, config: TimeIntervalElapsedEventConfig) -> None:
        self.interval_sec = timedelta(microseconds=config.interval_sec * 1000000)

    @classmethod
    def config_type(cls) -> type[TimeIntervalElapsedEventConfig]:
        return TimeIntervalElapsedEventConfig

    @classmethod
    def published_keys(cls) -> frozenset[str]:
        return frozenset({"event_time", "interval_sec"})
