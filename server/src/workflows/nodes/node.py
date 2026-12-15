##
## EPITECH PROJECT, 2026
## CosmArea - workflows.nodes module
## File description:
## Node base class
##

from abc import ABC, abstractmethod
from typing import Any, Literal

from ..errors import *

__all__ = ["WorkflowNode", "WorkflowNodeType"]


type WorkflowNodeType = Literal["control", "transform", "reaction"]


class WorkflowNode(ABC):
    __slots__ = {"_id", "_next"}

    def __init__(self, id: str, next: str | None = None) -> None:
        self._id: str = id
        self._next: str | None = next

    @property
    def id(self) -> str:
        return self._id

    @property
    def next(self) -> str | None:
        return self._next

    @classmethod
    @abstractmethod
    def from_data(cls, node_id: str, node_next: str | None, data: dict[str, Any]) -> WorkflowNode:
        raise TypeError(f"{cls.__name__} doesn't support instantiation")

    @abstractmethod
    def to_data(self) -> dict[str, Any]:
        return {
            "id": self._id,
            "next": self.next,
        }

    @classmethod
    def parse(cls, data: dict[str, Any]) -> WorkflowNode:
        """
        Parses a node object into the appropriate
        workflow type. If the node doesn't match
        any known type, or isn't formatted properly,
        a ParseError is raised instead.
        """
        try:
            return cls._parse_unsafe(data)
        except Exception as base_err:
            raise ParseError(base_err, "failed to parse workflow node") from None

    @classmethod
    def _parse_unsafe(cls, data: dict[str, Any]) -> WorkflowNode:
        node_id = data["id"]
        if not isinstance(node_id, str):
            raise TypeError("Node ID must be str")

        node_next = data.get("next")  # optional
        if node_next is not None and not isinstance(node_next, str):
            raise TypeError("Node next must be str")

        from .control_node import ControlWorkflowNode
        from .reaction_node import ReactionWorkflowNode
        from .transform_node import TransformWorkflowNode

        workflow_node_types: dict[WorkflowNodeType, type[WorkflowNode]] = {
            "control": ControlWorkflowNode,
            "transform": TransformWorkflowNode,
            "reaction": ReactionWorkflowNode,
        }

        node_type = workflow_node_types[data["type"]]
        return node_type.from_data(node_id, node_next, data)  # NOQA

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(id={self.id})"
