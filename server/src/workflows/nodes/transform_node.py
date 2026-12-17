##
## EPITECH PROJECT, 2026
## CosmArea - workflows.nodes module
## File description:
## transform_node file
##

from typing import Any

from .node import WorkflowNode

__all__ = ["TransformWorkflowNode"]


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
    def from_data(cls, node_id: str, node_next: str | None, data: dict[str, Any]) -> WorkflowNode:
        return cls(node_id, data["transform"], node_next)

    def to_data(self) -> dict[str, Any]:
        return super().to_data() | {
            "type": "transform",
            "transform": self._transform,
        }
