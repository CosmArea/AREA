##
## EPITECH PROJECT, 2026
## CosmArea - services.builtin module
## File description:
## __init__ file
##

# FIXME: abs imports
from typing import Any

from src.services.info import ServiceInfo
from src.workflows.event import *
from src.workflows.reaction import *

from .events import *
from .reactions import *

__all__ = ["INFO", "load"]


INFO = ServiceInfo(
    slug="builtin",
    name="AREA",
    description="Tools built into AREA, mostly to try a workflow out.",
    color="#5B3FD9",
    icon="cog-outline",
)


def load(
    workflow_events: dict[str, type[WorkflowEvent[Any]]],
    workflow_reactions: dict[str, type[WorkflowReaction[Any]]],
) -> None:
    workflow_events["builtin.time.interval_elapsed"] = TimeIntervalElapsedEvent
    workflow_reactions["builtin.logs.new_message"] = LogsNewMessageReaction
