##
## EPITECH PROJECT, 2026
## CosmArea - workflows module
## File description:
## reaction interface
##

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel

__all__ = ["WorkflowReaction", "WORKFLOW_REACTIONS"]


class WorkflowReaction[T: BaseModel | None = None](ABC):
    @abstractmethod
    def __init__(self) -> None:
        """
        Note: the constructor for all
        workflow reactions *must* be
        able to take no arguments.
        """
        pass

    @abstractmethod
    def execute(self, data: Any | None) -> Any | None:
        """
        Executes the reaction with the
        specified data and returns its
        result.
        """
        raise NotImplementedError

    @abstractmethod
    def set_config(self, config: T) -> None:
        """
        Sets the config of self to the
        specified one.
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


WORKFLOW_REACTIONS: dict[str, type[WorkflowReaction[Any]]] = {}
