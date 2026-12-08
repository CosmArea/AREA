##
## EPITECH PROJECT, 2026
## CosmArea - workflows.executor module
## File description:
## NodeLogger class
##

from typing import Any

from ..workflow_nodes import *
from .node_executor import NodeExecutor, NodeNext


__all__ = ["NodeLogger"]


class NodeLogger(NodeExecutor):
    __slots__ = {"_if_branch_to_follow", "_execution_count"}
    if_default_branch = True

    def __init__(self) -> None:
        self._visit_queue: dict[str, Any] = {}
        self._execution_count: dict[str, int] = {}

    def execute_start_control_node(self, input: Any, node: StartControlWorkflowNode) -> tuple[Any, NodeNext]:
        self._update_execution_count(node)
        self._log_node(input, node)
        return input, node.next

    def execute_end_control_node(self, input: Any, node: EndControlWorkflowNode) -> tuple[Any, NodeNext]:
        self._update_execution_count(node)
        self._log_node(input, node)

        if not self._visit_queue:
            return input, node.next

        next_node, next_input = self._visit_queue.popitem()
        return next_input, next_node

    def execute_if_control_node(self, input: Any, node: IfControlWorkflowNode) -> tuple[Any, NodeNext]:
        self._update_execution_count(node)

        if self._execution_count[node.id] == 1:
            self._visit_queue[node.id] = input  # visit other branch

        branch_to_follow = bool(self._execution_count[node.id] % 2) == self.if_default_branch

        self._log_node(input, node, extra_message=f"branch: {str(branch_to_follow).lower()}")
        input = f"    {input}"
        return input, node.next_true if branch_to_follow is True else node.next_false

    def execute_transform_node(self, input: Any, node: TransformWorkflowNode) -> tuple[Any, NodeNext]:
        self._update_execution_count(node)
        self._log_node(input, node)
        return input, node.next

    def execute_reaction_node(self, input: Any, node: ReactionWorkflowNode) -> tuple[Any, NodeNext]:
        self._update_execution_count(node)
        self._log_node(input, node)
        return input, node.next

    def _update_execution_count(self, node: WorkflowNode) -> None:
        self._execution_count.setdefault(node.id, 0)
        self._execution_count[node.id] += 1

    def _log_node(self, input: str, node: WorkflowNode, /, *, extra_message: str = "") -> None:
        extra_message = f"; {extra_message}" if extra_message else extra_message
        print(f"{input} - {node !r}{extra_message}")
