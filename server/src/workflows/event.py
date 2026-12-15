##
## EPITECH PROJECT, 2026
## CosmArea - workflows module
## File description:
## event interface
##

from abc import ABC, abstractmethod
from pydantic import BaseModel
from typing import Any


__all__ = ["WorkflowEvent", "WORKFLOW_EVENTS"]


class WorkflowEvent(ABC):
    @classmethod
    def config_type(cls) -> type[BaseModel] | None:
        """
        Returns a pydantic model that describes
        the expected config format. If the event
        requires no configuration (in other words:
        if the config is ignored), `None` should be
        returned instead.
        """
        return None

    @abstractmethod
    def poll(self, config: Any | None = None) -> bool:
        """
        Polls the event to determine if
        a workflow should be triggered
        or not.
        Returns True if the workflow
        should be triggered, and false
        if not.
        """
        raise NotImplementedError

    @abstractmethod
    def fetch_content(self, config: Any | None = None) -> Any | None:
        """
        Retrieves the content of the
        last triggered event (if any).
        This function will not get called
        by the workflow engine unless a
        poll() returns True (i.e. the
        event was triggered).
        """
        raise NotImplementedError


WORKFLOW_EVENTS: dict[str, type[WorkflowEvent]] = {}
