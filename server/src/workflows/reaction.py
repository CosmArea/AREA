##
## EPITECH PROJECT, 2026
## CosmArea - workflows module
## File description:
## reaction interface
##

from abc import ABC, abstractmethod
from typing import Any, ClassVar

from pydantic import BaseModel

__all__ = ["WorkflowReaction", "WORKFLOW_REACTIONS"]


class WorkflowReaction[T: BaseModel | dict[str, Any] = dict[str, Any]](ABC):
    # Shown to users by the clients, through GET /about.json. Every registered type sets both.
    name: ClassVar[str] = ""  # e.g. "Create issue"
    description: ClassVar[str] = ""  # one sentence: what the REAction does

    def __init__(self) -> None:
        """
        Note: the constructor for all
        workflow reactions *must* be
        able to take no arguments.
        """
        return

    @abstractmethod
    def execute(self, data: Any | None) -> Any | None:
        """
        Executes the reaction with the
        specified data and returns its
        result.
        """
        raise NotImplementedError

    def set_config(self, config: T) -> None:
        """
        Sets the config of self to the
        specified one.
        """
        return

    @classmethod
    def config_type(cls) -> type[T]:
        """
        Returns a pydantic model that describes
        the expected config format. If the config
        is in no particular format, overriding this
        method is not necessary.
        """
        return dict  # type: ignore[return-value]

    @classmethod
    def published_keys(cls) -> frozenset[str] | None:
        """
        Returns the keys of the object this reaction
        outputs. Expressions of the next node may only
        read these. None means that the keys are only
        known when the workflow runs: nothing is checked.
        """
        return None


WORKFLOW_REACTIONS: dict[str, type[WorkflowReaction[Any]]] = {}
