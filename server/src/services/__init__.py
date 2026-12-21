##
## EPITECH PROJECT, 2026
## CosmArea - services module
## File description:
## __init__ file
##

from typing import Any

from src.workflows.event import WORKFLOW_EVENTS, WorkflowEvent
from src.workflows.reaction import WORKFLOW_REACTIONS, WorkflowReaction

from . import area_mobile, builtin, github, open_meteo, telegram, timer

__all__ = ["SERVICES", "load_all"]

PACKAGES = [builtin, telegram, timer, open_meteo, github, area_mobile]

# In the order the clients list them.
SERVICES = [package.INFO for package in PACKAGES]


def load_all(
    events: dict[str, type[WorkflowEvent[Any]]] = WORKFLOW_EVENTS,
    reactions: dict[str, type[WorkflowReaction[Any]]] = WORKFLOW_REACTIONS,
) -> None:
    """Registers the events and reactions of every service package."""
    for package in PACKAGES:
        package.load(events, reactions)
