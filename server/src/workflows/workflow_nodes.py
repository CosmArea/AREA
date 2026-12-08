##
## EPITECH PROJECT, 2026
## CosmArea - workflows module
## File description:
## workflow_nodes file
##

from abc import ABC, abstractclassmethod, abstractmethod
from typing import Literal, Self, Any
from .errors import *


__all__ = ["WorkflowNode", "ControlWorkflowNode", "TransformWorkflowNode", "ReactionWorkflowNode"]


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

    @abstractclassmethod
    def from_data(cls, node_id: str, node_next: str | None, data: dict) -> Self:
        raise TypeError(f"{cls.__name__} doesn't support instantiation")

    @abstractmethod
    def to_data(self) -> dict[str, Any]:
        return {
            "id": self._id,
            "next": self.next,
        }

    @classmethod
    def parse(cls, data: dict) -> ControlWorkflowNode | TransformWorkflowNode | ReactionWorkflowNode:
        """
        Parses a node object into the appropriate workflow type.
        If the node doesn't match any known type, or isn't formatted
        properly,
        """
        try:
            return cls._parse_unsafe(data)
        except Exception as base_err:
            raise ParseError(base_err, "failed to parse workflow node")

    @classmethod
    def _parse_unsafe(cls, data: dict) -> ControlWorkflowNode | TransformWorkflowNode | ReactionWorkflowNode:
        node_id = data["id"]
        if not isinstance(node_id, str):
            raise TypeError("Node ID must be str")

        node_next = data.get("next")  # optional
        if node_next is not None and not isinstance(node_next, str):
            raise TypeError("Node next must be str")

        node_type = WORKFLOW_NODE_TYPES[data["type"]]
        return node_type.from_data(node_id, node_next, data)  # NOQA

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(id={self.id})"


class ControlWorkflowNode(WorkflowNode):
    __slots__ = {"_control"}

    def __init__(self, id: str, next: str | None = None):
        super().__init__(id, next)

    @classmethod
    def from_data(cls, node_id: str, node_next: str | None, data: dict) -> Self:
        return cls(node_id, node_next)

    def to_data(self) -> dict[str, Any]:
        return super().to_data() | {
            "type": "control",
        }


class TransformWorkflowNode(WorkflowNode):
    def __init__(self, id: str, next: str | None = None):
        super().__init__(id, next)

    @classmethod
    def from_data(cls, node_id: str, node_next: str | None, data: dict) -> Self:
        return cls(node_id, node_next)

    def to_data(self) -> dict[str, Any]:
        return super().to_data() | {
            "type": "transform",
        }


class ReactionWorkflowNode(WorkflowNode):
    def __init__(self, id: str, next: str | None = None):
        super().__init__(id, next)

    @classmethod
    def from_data(cls, node_id: str, node_next: str | None, data: dict) -> Self:
        return cls(node_id, node_next)

    def to_data(self) -> dict[str, Any]:
        return super().to_data() | {
            "type": "reaction",
        }


WORKFLOW_NODE_TYPES: dict[WorkflowNodeType, type[WorkflowNode]] = {
    "control": ControlWorkflowNode,
    "transform": TransformWorkflowNode,
    "reaction": ReactionWorkflowNode,
}
