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


class EveryIntervalEvent(WorkflowEvent[EveryIntervalConfig]):
    """Fires once per elapsed interval. Missed ticks (server down) fire once, not in a burst."""

    def __init__(self) -> None:
        super().__init__()
        self.interval = timedelta(minutes=1)
        self.next_at: datetime = clock.now() + self.interval

    def set_config(self, config: EveryIntervalConfig) -> None:
        self.interval = timedelta(**{config.unit: config.every})
        self.next_at = clock.now() + self.interval

    def poll(self) -> bool:
        return clock.now() >= self.next_at


    @classmethod
    def config_type(cls) -> type[EveryIntervalConfig]:
        return EveryIntervalConfig
