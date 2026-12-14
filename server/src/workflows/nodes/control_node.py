##
## EPITECH PROJECT, 2026
## CosmArea - workflows.nodes module
## File description:
## control_node file
##

from abc import abstractclassmethod
from typing import Any, Literal, Self

from .node import WorkflowNode

__all__ = [
    "ControlWorkflowNode",
    "StartControlWorkflowNode",
    "EndControlWorkflowNode",
    "IfControlWorkflowNode",
]


type ControlWorkflowNodeType = Literal["start", "end", "if"]


class ControlWorkflowNode(WorkflowNode):
    @abstractclassmethod
    def from_data(cls, node_id: str, node_next: str | None, data: dict) -> Self:
        control_type = CONTROL_WORKFLOW_NODE_TYPES[data["control"]]
        return control_type.from_data(node_id, node_next, data)  # NOQA

    def to_data(self) -> dict[str, Any]:
        return super().to_data() | {"type": "control"}


class StartControlWorkflowNode(ControlWorkflowNode):
    __slots__ = {"_config", "_event_type"}

    def __init__(
        self,
        id: str,
        event_type: str,
        next: str | None = None,
        config: dict[str, Any] | None = None,
    ) -> None:
        config: dict[str, Any] = config if config is not None else {}

        if not isinstance(event_type, str):
            raise TypeError(
                f"'event_type' in {self.__class__.__name__} must be "
                f"of type 'str' (got {type(event_type).__name__})"
            )
        if not isinstance(config, dict):
            raise TypeError(
                f"'config' in {self.__class__.__name__} must be "
                f"of type 'dict' (got {type(config).__name__})"
            )

        super().__init__(id, next)
        self._event_type = event_type
        self._config = config

    @property
    def event_type(self) -> str:
        return self._event_type

    @property
    def config(self) -> dict[str, Any]:
        return self._config

    @classmethod
    def from_data(cls, node_id: str, node_next: str | None, data: dict) -> Self:
        return cls(node_id, data["event-type"], node_next, data.get("config"))

    def to_data(self) -> dict[str, Any]:
        return super().to_data() | {
            "control": "start",
            "event-type": self._event_type,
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


CONTROL_WORKFLOW_NODE_TYPES: dict[ControlWorkflowNodeType, type[ControlWorkflowNode]] = {
    "start": StartControlWorkflowNode,
    "end": EndControlWorkflowNode,
    "if": IfControlWorkflowNode,
}
