##
## EPITECH PROJECT, 2026
## CosmArea - services.timer module
## File description:
## Timer service: time-based Actions, no account needed
##

from typing import Any

from src.services.info import ServiceInfo
from src.workflows.event import WorkflowEvent
from src.workflows.reaction import WorkflowReaction

from .daily import DailyAtEvent
from .interval import EveryIntervalEvent

__all__ = ["INFO", "DailyAtEvent", "EveryIntervalEvent", "load"]


INFO = ServiceInfo(
    slug="timer",
    name="Timer",
    description="Start workflows at a time of day or at a regular interval.",
    color="#B3361B",
    icon="timer-outline",
)


def load(
    workflow_events: dict[str, type[WorkflowEvent[Any]]],
    workflow_reactions: dict[str, type[WorkflowReaction[Any]]],
) -> None:
    workflow_events["timer.every_interval"] = EveryIntervalEvent
    workflow_events["timer.daily_at"] = DailyAtEvent
