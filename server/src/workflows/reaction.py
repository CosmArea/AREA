##
## EPITECH PROJECT, 2026
## CosmArea - workflows module
## File description:
## reaction interface
##

from abc import ABC, abstractmethod
from typing import Any, Self


__all__ = ["WorkflowReaction", "WORKFLOW_REACTIONS"]


class WorkflowReaction(ABC):
    @abstractmethod
    def execute(self, data: Any | None, config: Any | None = None) -> Any | None:
        """
        Executes the reaction with the
        specified data and returns its
        result.
        """
        raise NotImplementedError

    def copy(self) -> Self:
        """
        Copies the current instance
        as a new, independent instance.
        """
        return self.__class__()


WORKFLOW_REACTIONS: dict[str, WorkflowReaction] = {}
