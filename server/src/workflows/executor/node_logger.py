##
## EPITECH PROJECT, 2026
## CosmArea - workflows.executor module
## File description:
## NodeLogger class
##

from typing import Any

from ..execution_context import ExecutionContext
from ..nodes import *
from .node_executor import NodeExecutor, NodeNext

__all__ = ["NodeLogger"]


class NodeLogger(NodeExecutor):
    __slots__ = {"_if_branch_to_follow", "_execution_count", "_indent"}
    if_default_branch = True

    def __init__(self, indent: str = "    ") -> None:
        self._visit_queue: dict[str, Any] = {}
        self._execution_count: dict[str, int] = {}
        self._indent = indent

    def execute_start_control_node(
        self, node: StartControlWorkflowNode, ctx: ExecutionContext
    ) -> NodeNext:
        self._update_execution_count(node)
        print(f"{node!r}; type: {node.event_type!r}")
        ctx.set_output("")
        return node.next

    def execute_end_control_node(
        self, node: EndControlWorkflowNode, ctx: ExecutionContext
    ) -> NodeNext:
        self._update_execution_count(node)
        self._log_node(ctx.input, node)

        if not self._visit_queue:
            return node.next

        next_node, output = self._visit_queue.popitem()
        ctx.set_output(output)
        return next_node

    def execute_if_control_node(
        self, node: IfControlWorkflowNode, ctx: ExecutionContext
    ) -> NodeNext:
        self._update_execution_count(node)

        if self._execution_count[node.id] == 1:
            self._visit_queue[node.id] = ctx.input  # visit other branch later

        branch_to_follow = bool(self._execution_count[node.id] % 2) == self.if_default_branch

        self._log_node(ctx.input, node, extra_message=f"branch: {str(branch_to_follow).lower()}")
        ctx.set_output(f"{self._indent}{ctx.input}")
        return node.next_true if branch_to_follow is True else node.next_false

    def execute_transform_node(
        self, node: TransformWorkflowNode, ctx: ExecutionContext
    ) -> NodeNext:
        self._update_execution_count(node)
        self._log_node(ctx.input, node)
        return node.next

    def execute_reaction_node(self, node: ReactionWorkflowNode, ctx: ExecutionContext) -> NodeNext:
        self._update_execution_count(node)
        self._log_node(ctx.input, node)
        return node.next

    def _update_execution_count(self, node: WorkflowNode) -> None:
        self._execution_count.setdefault(node.id, 0)
        self._execution_count[node.id] += 1

    def _log_node(self, input: str, node: WorkflowNode, /, *, extra_message: str = "") -> None:
        extra_message = f"; {extra_message}" if extra_message else extra_message
        print(f"{input} - {node!r}{extra_message}")
