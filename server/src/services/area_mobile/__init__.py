##
## EPITECH PROJECT, 2026
## CosmArea - services.area_mobile module
## File description:
## AREA mobile service: the AREA Android app itself
##

from typing import Any

from src.services.info import ServiceInfo
from src.workflows.event import WorkflowEvent
from src.workflows.reaction import WorkflowReaction

from .button import ButtonPressedEvent

__all__ = ["INFO", "ButtonPressedEvent", "load"]


INFO = ServiceInfo(
    slug="area_mobile",
    name="AREA mobile",
    description="Start workflows from the AREA app on your phone.",
    color="#AD1457",
    icon="cellphone",
)


def load(
    workflow_events: dict[str, type[WorkflowEvent[Any]]],
    workflow_reactions: dict[str, type[WorkflowReaction[Any]]],
) -> None:
    workflow_events["area_mobile.button_pressed"] = ButtonPressedEvent
