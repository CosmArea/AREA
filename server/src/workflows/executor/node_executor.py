##
## EPITECH PROJECT, 2026
## CosmArea - workflows.executor module
## File description:
## NodeExecutor class
##

from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import Any

from ..execution_context import *
from ..nodes import *

__all__ = ["NodeExecutor", "NodeNext"]


type NodeNext = str | None


class NodeExecutor(ABC):
    """
    NodeExecutor base class.

    Node executors are responsible for
    running logic for specified nodes.
    """

    def __call__(self, node: WorkflowNode, ctx: ExecutionContext) -> NodeNext:
        type_lookup: dict[type[WorkflowNode], Callable[[Any, ExecutionContext], NodeNext]] = {
            IfControlWorkflowNode: self.execute_if_control_node,
            StartControlWorkflowNode: self.execute_start_control_node,
            EndControlWorkflowNode: self.execute_end_control_node,
            TransformWorkflowNode: self.execute_transform_node,
            ReactionWorkflowNode: self.execute_reaction_node,
        }

        return type_lookup[node.__class__](node, ctx)

    @abstractmethod
    def execute_start_control_node(
        self, node: StartControlWorkflowNode, ctx: ExecutionContext
    ) -> NodeNext:
        pass

    @abstractmethod
    def execute_end_control_node(
        self, node: EndControlWorkflowNode, ctx: ExecutionContext
    ) -> NodeNext:
        pass

    @abstractmethod
    def execute_if_control_node(
        self, node: IfControlWorkflowNode, ctx: ExecutionContext
    ) -> NodeNext:
        pass

    @abstractmethod
    def execute_transform_node(
        self, node: TransformWorkflowNode, ctx: ExecutionContext
    ) -> NodeNext:
        pass

    @abstractmethod
    def execute_reaction_node(self, node: ReactionWorkflowNode, ctx: ExecutionContext) -> NodeNext:
        pass

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}()"
