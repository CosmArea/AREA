##
## EPITECH PROJECT, 2026
## CosmArea - workflows.executor module
## File description:
## NodeExecutor class
##

from abc import ABC, abstractmethod
from typing import Any

from ..workflow_nodes import *


__all__ = ["NodeExecutor", "NodeNext"]


type NodeNext = str | None


class NodeExecutor(ABC):
    """
    NodeExecutor base class.

    Node executors are responsible for
    running logic for specified nodes.
    """
    def __call__(self, input: Any, node: WorkflowNode) -> tuple[Any, NodeNext]:
        type_lookup = {
            IfControlWorkflowNode:    self.execute_if_control_node,
            StartControlWorkflowNode: self.execute_start_control_node,
            EndControlWorkflowNode:   self.execute_end_control_node,
            TransformWorkflowNode:    self.execute_transform_node,
            ReactionWorkflowNode:     self.execute_reaction_node,
        }

        return type_lookup[node.__class__](input, node)  # NOQA

    @abstractmethod
    def execute_start_control_node(self, input: Any, node: StartControlWorkflowNode) -> tuple[Any, NodeNext]:
        pass

    @abstractmethod
    def execute_end_control_node(self, input: Any, node: EndControlWorkflowNode) -> tuple[Any, NodeNext]:
        pass

    @abstractmethod
    def execute_if_control_node(self, input: Any, node: IfControlWorkflowNode) -> tuple[Any, NodeNext]:
        pass

    @abstractmethod
    def execute_transform_node(self, input: Any, node: TransformWorkflowNode) -> tuple[Any, NodeNext]:
        pass

    @abstractmethod
    def execute_reaction_node(self, input: Any, node: ReactionWorkflowNode) -> tuple[Any, NodeNext]:
        pass

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}()"
