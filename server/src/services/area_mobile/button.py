##
## EPITECH PROJECT, 2026
## CosmArea - services.area_mobile module
## File description:
## Action: the Run button of a workflow, pressed in the mobile app
##

from typing import Any

from src.workflows import current
from src.workflows.event import WorkflowEvent

from . import presses

__all__ = ["ButtonPressedEvent"]


class ButtonPressedEvent(WorkflowEvent):
    """Fires once per press, in order. Presses made while a run goes on wait for the next poll."""

    name = "Button pressed"
    description = "Starts the workflow when you press its Run button in the AREA mobile app."

    def __init__(self) -> None:
        super().__init__()
        self.content: dict[str, Any] = {}

    def poll(self) -> bool:
        workflow_id = current.workflow_id()
        pressed_at = presses.take(workflow_id) if workflow_id is not None else None
        self.content = {"pressed_at": pressed_at.isoformat()} if pressed_at else {}
        return pressed_at is not None

    def fetch_content(self) -> dict[str, Any]:
        return self.content

    @classmethod
    def published_keys(cls) -> frozenset[str]:
        return frozenset({"pressed_at"})
