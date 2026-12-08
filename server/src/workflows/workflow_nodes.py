##
## EPITECH PROJECT, 2026
## CosmArea - workflows module
## File description:
## workflow_nodes file
##

from abc import ABC, abstractclassmethod, abstractmethod
from typing import Literal, Self, Any
from .errors import *


__all__ = [
    "WorkflowNode",
    "ControlWorkflowNode", "TransformWorkflowNode", "ReactionWorkflowNode",
    "StartControlWorkflowNode", "EndControlWorkflowNode", "IfControlWorkflowNode",
]


type WorkflowNodeType = Literal["control", "transform", "reaction"]
type ControlWorkflowNodeType = Literal["start", "end", "if"]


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
        Parses a node object into the appropriate
        workflow type. If the node doesn't match
        any known type, or isn't formatted properly,
        a ParseError is raised instead.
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
    @abstractclassmethod
    def from_data(cls, node_id: str, node_next: str | None, data: dict) -> Self:
        control_type = CONTROL_WORKFLOW_NODE_TYPES[data["control"]]
        return control_type.from_data(node_id, node_next, data)  # NOQA

    def to_data(self) -> dict[str, Any]:
        return super().to_data() | {"type": "control"}


class StartControlWorkflowNode(ControlWorkflowNode):
    __slots__ = {"_config"}

    def __init__(self, id: str, next: str | None = None, config: dict[str, Any] | None = None) -> None:
        config: dict[str, Any] = config if config is not None else {}

        if not isinstance(config, dict):
            raise TypeError(f"'config' in {self.__class__.__name__} must be of type 'dict' (got {type(config).__name__})")

        super().__init__(id, next)
        self._config = config

    @property
    def config(self) -> dict[str, Any]:
        return self._config

    @classmethod
    def from_data(cls, node_id: str, node_next: str | None, data: dict) -> Self:
        return cls(node_id, node_next, data.get("config"))

    def to_data(self) -> dict[str, Any]:
        return super().to_data() | {
            "control": "start",
            "config": self._config,
        }

class EndControlWorkflowNode(ControlWorkflowNode):
    __slots__ = {"_success"}

    def __init__(self, id: str, success: bool = True) -> None:
        super().__init__(id, None)  # can't have a node next to end
        self._success: bool = success

    @property
    def success(self) -> bool:
        return self._success

    @classmethod
    def from_data(cls, node_id: str, node_next: str | None, data: dict) -> Self:
        success = data.get("success")
        success = success if success is not None else True  # do the check here since the user
                                                            # may set success to None / null
        if not isinstance(success, bool):
            raise TypeError("start control node's 'success' must be of type 'bool' (or unset)")

        return cls(node_id, success)

    def to_data(self) -> dict[str, Any]:
        data = super().to_data() | {
            "control": "end",
            "success": self._success,
        }

        if "next" in data:
            data.pop("next")

        return data


class IfControlWorkflowNode(ControlWorkflowNode):
    __slots__ = {"_condition", "_next_true", "_next_false"}

    def __init__(self, id: str, condition: str, next_true: str, next_false: str) -> None:
        if not isinstance(condition, str):
            raise TypeError("'condition' in IfControlWorkflowNode must be of type 'str'")
        if not isinstance(next_true, str):
            raise TypeError("'next_true' in IfControlWorkflowNode must be of type 'str'")
        if not isinstance(next_false, str):
            raise TypeError("'next_false' in IfControlWorkflowNode must be of type 'str'")

        super().__init__(id, None)  # next is controlled by next_true and next_false
        self._condition: str = condition
        self._next_true: str = next_true
        self._next_false: str = next_false

    @property
    def condition(self) -> str:
        return self._condition

    @property
    def next_true(self) -> str:
        return self._next_true

    @property
    def next_false(self) -> str:
        return self._next_false

    @classmethod
    def from_data(cls, node_id: str, node_next: str | None, data: dict) -> Self:
        # ignore node_next
        return cls(node_id, data["condition"], data["next_true"], data["next_false"])

    def to_data(self) -> dict[str, Any]:
        data = super().to_data() | {
            "control": "if",
            "condition": self._condition,
            "next_true": self._next_true,
            "next_false": self._next_false,
        }

        if "next" in data:
            data.pop("next")

        return data


class TransformWorkflowNode(WorkflowNode):
    __slots__ = {"_transform"}

    def __init__(self, id: str, transform: str, next: str | None = None):
        if not isinstance(transform, str):
            raise TypeError("'transform' in TransformWorkflowNode must be of type 'str'")

        super().__init__(id, next)
        self._transform: str = transform

    @property
    def transform(self) -> str:
        return self._transform

    @classmethod
    def from_data(cls, node_id: str, node_next: str | None, data: dict) -> Self:
        return cls(node_id, data["transform"], node_next)

    def to_data(self) -> dict[str, Any]:
        return super().to_data() | {
            "type": "transform",
            "transform": self._transform,
        }


class ReactionWorkflowNode(WorkflowNode):
    __slots__ = {"_reaction_type", "_config"}

    def __init__(self, id: str, reaction_type: str, config: dict[str, Any] | None = None, next: str | None = None):
        config = config if config is not None else {}

        if not isinstance(reaction_type, str):
            raise TypeError("'reaction-type' in ReactionWorkflowNode must be of type 'str'")
        if not isinstance(config, dict):
            raise TypeError("'config' in ReactionWorkflowNode must be of type 'dict'")

        super().__init__(id, next)
        self._reaction_type = reaction_type
        self._config = config

    @property
    def reaction_type(self) -> str:
        return self._reaction_type

    @property
    def config(self) -> dict[str, Any]:
        return self.config

    @classmethod
    def from_data(cls, node_id: str, node_next: str | None, data: dict) -> Self:
        return cls(node_id, data["reaction-type"], data["config"], node_next)

    def to_data(self) -> dict[str, Any]:
        return super().to_data() | {
            "type": "reaction",
            "reaction-type": self._reaction_type,
            "config": self._config,
        }


WORKFLOW_NODE_TYPES: dict[WorkflowNodeType, type[WorkflowNode]] = {
    "control": ControlWorkflowNode,
    "transform": TransformWorkflowNode,
    "reaction": ReactionWorkflowNode,
}

CONTROL_WORKFLOW_NODE_TYPES: dict[ControlWorkflowNodeType, type[ControlWorkflowNode]] = {
    "start": StartControlWorkflowNode,
    "end": EndControlWorkflowNode,
    "if": IfControlWorkflowNode,
}
