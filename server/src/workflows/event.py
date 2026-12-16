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


class WorkflowEvent[T: BaseModel | dict[str, Any] = dict[str, Any]](ABC):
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
    def config_type(cls) -> type[T]:
        """
        Returns a pydantic model that describes
        the expected config format. If the config
        is in no particular format, overriding this
        method is not necessary.
        """
        return dict  # type: ignore[return-value]


WORKFLOW_EVENTS: dict[str, type[WorkflowEvent[Any]]] = {}
