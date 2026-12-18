##
## EPITECH PROJECT, 2026
## CosmArea - workflows.nodes module
## File description:
## reaction_node file
##

from typing import Any

from .node import WorkflowNode

__all__ = ["ReactionWorkflowNode"]


class ReactionWorkflowNode(WorkflowNode):
    __slots__ = {"_reaction_type", "_config"}

    def __init__(
        self,
        id: str,
        reaction_type: str,
        config: dict[str, Any] | None = None,
        next: str | None = None,
    ):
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
        return self._config

    @classmethod
    def from_data(cls, node_id: str, node_next: str | None, data: dict[str, Any]) -> WorkflowNode:
        return cls(node_id, data["reaction-type"], data.get("config"), node_next)

    def to_data(self) -> dict[str, Any]:
        return super().to_data() | {
            "type": "reaction",
            "reaction-type": self._reaction_type,
            "config": self._config,
        }
