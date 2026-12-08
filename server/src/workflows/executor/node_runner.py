##
## EPITECH PROJECT, 2026
## CosmArea - workflows.executor module
## File description:
## NodeRunner class
##

from typing import Any
import jsonata

from ..workflow_nodes import *
from .node_executor import NodeExecutor, NodeNext


__all__ = ["NodeRunner"]


class NodeRunner(NodeExecutor):
    def execute_start_control_node(self, input: Any, node: StartControlWorkflowNode) -> tuple[Any, NodeNext]:
        return input, node.next

    def execute_end_control_node(self, input: Any, node: EndControlWorkflowNode) -> tuple[Any, NodeNext]:
        return input, node.next

    def execute_if_control_node(self, input: Any, node: IfControlWorkflowNode) -> tuple[Any, NodeNext]:
        condition = jsonata.Jsonata(node.condition)
        is_true = bool(condition.evaluate(input))
        return input, node.next_true if is_true else node.next_false

    def execute_transform_node(self, input: Any, node: TransformWorkflowNode) -> tuple[Any, NodeNext]:
        transform = jsonata.Jsonata(node.transform)
        output = transform.evaluate(input)
        return output, node.next

    def execute_reaction_node(self, input: Any, node: ReactionWorkflowNode) -> tuple[Any, NodeNext]:
        return input, node.next
