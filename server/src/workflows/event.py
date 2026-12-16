##
## EPITECH PROJECT, 2026
## CosmArea - workflows module
## File description:
## event interface
##

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel

__all__ = ["WorkflowEvent", "WORKFLOW_EVENTS"]


class WorkflowEvent[T: BaseModel | None = None](ABC):
    @abstractmethod
    def __init__(self) -> None:
        """
        Note: the constructor for all
        workflow reactions *must* be
        able to take no arguments.
        """
        pass

    @abstractmethod
    def poll(self) -> bool:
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
    def fetch_content(self) -> Any | None:
        """
        Retrieves the content of the
        last triggered event (if any).
        This function will not get called
        by the workflow engine unless a
        poll() returns True (i.e. the
        event was triggered).
        """
        raise NotImplementedError

    @abstractmethod
    def set_config(self, config: T) -> None:
        """
        Sets the config of self to the
        specified one. This method is
        guaranteed to be called before
        `poll` and `fetch_content`.
        """
        raise NotImplementedError

    @classmethod
    @abstractmethod
    def config_type(cls) -> type[T]:
        """
        Returns a pydantic model that describes
        the expected config format. If the event
        requires no configuration (in other words:
        if the config is ignored), `None` should be
        returned instead.
        """
        raise NotImplementedError


WORKFLOW_EVENTS: dict[str, type[WorkflowEvent[Any]]] = {}
