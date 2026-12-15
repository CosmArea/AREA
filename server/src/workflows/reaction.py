##
## EPITECH PROJECT, 2026
## CosmArea - workflows module
## File description:
## reaction interface
##

from abc import ABC, abstractmethod
from pydantic import BaseModel
from typing import Any

__all__ = ["WorkflowReaction", "WORKFLOW_REACTIONS"]


class WorkflowReaction(ABC):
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
    def execute(self, data: Any | None, config: Any | None = None) -> Any | None:
        """
        Executes the reaction with the
        specified data and returns its
        result.
        """
        raise NotImplementedError


WORKFLOW_REACTIONS: dict[str, type[WorkflowReaction]] = {}
