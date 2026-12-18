##
## EPITECH PROJECT, 2026
## CosmArea - services.timer module
## File description:
## Timer service: time-based Actions, no account needed
##

from typing import Any

from src.workflows.event import WorkflowEvent
from src.workflows.reaction import WorkflowReaction

from .daily import DailyAtEvent
from .interval import EveryIntervalEvent

__all__ = ["DailyAtEvent", "EveryIntervalEvent", "load"]


def load(
    workflow_events: dict[str, type[WorkflowEvent[Any]]],
    workflow_reactions: dict[str, type[WorkflowReaction[Any]]],
) -> None:
    workflow_events["timer.every_interval"] = EveryIntervalEvent
    workflow_events["timer.daily_at"] = DailyAtEvent
