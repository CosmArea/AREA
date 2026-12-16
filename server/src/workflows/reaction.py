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


class WorkflowReaction[T: BaseModel | dict[str, Any] = dict[str, Any]](ABC):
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
    def config_type(cls) -> type[T]:
        """
        Returns a pydantic model that describes
        the expected config format. If the config
        is in no particular format, overriding this
        method is not necessary.
        """
        return dict  # type: ignore[return-value]


WORKFLOW_REACTIONS: dict[str, type[WorkflowReaction[Any]]] = {}
