##
## EPITECH PROJECT, 2026
## CosmArea - workflows.executor module
## File description:
## NodeRunner class
##

from typing import Any

from ..workflow_nodes import *
from .node_executor import NodeExecutor


__all__ = ["NodeRunner"]


class NodeRunner(NodeExecutor):
    def execute_start_control_node(self, input: Any, node: StartControlWorkflowNode) -> Any:
        pass

    def execute_end_control_node(self, input: Any, node: EndControlWorkflowNode) -> Any:
        pass

    def execute_if_control_node(self, input: Any, node: IfControlWorkflowNode) -> Any:
        pass

    def execute_transform_node(self, input: Any, node: TransformWorkflowNode) -> Any:
        pass

    def execute_reaction_node(self, input: Any, node: ReactionWorkflowNode) -> Any:
        pass
