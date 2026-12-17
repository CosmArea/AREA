##
## EPITECH PROJECT, 2026
## CosmArea - workflows.executor module
## File description:
## NodeRunner class
##

import jsonata

from ..event import *
from ..execution_context import *
from ..nodes import *
from ..reaction import *
from .node_executor import NodeExecutor, NodeNext

__all__ = ["NodeRunner"]


class NodeRunner(NodeExecutor):
    def execute_start_control_node(
        self, node: StartControlWorkflowNode, ctx: ExecutionContext
    ) -> NodeNext:
        event: WorkflowEvent = ctx.input
        ctx.set_output(event.fetch_content())
        return node.next

    def execute_end_control_node(
        self, node: EndControlWorkflowNode, ctx: ExecutionContext
    ) -> NodeNext:
        return node.next

    def execute_if_control_node(
        self, node: IfControlWorkflowNode, ctx: ExecutionContext
    ) -> NodeNext:
        condition = jsonata.Jsonata(node.condition)
        is_true = bool(condition.evaluate(ctx.jsonata_data))
        return node.next_true if is_true else node.next_false

    def execute_transform_node(
        self, node: TransformWorkflowNode, ctx: ExecutionContext
    ) -> NodeNext:
        transform = jsonata.Jsonata(node.transform)
        output = transform.evaluate(ctx.jsonata_data)
        ctx.set_output(output)
        return node.next

    def execute_reaction_node(self, node: ReactionWorkflowNode, ctx: ExecutionContext) -> NodeNext:
        reaction = WORKFLOW_REACTIONS[node.reaction_type]()

        reaction_config_model = reaction.config_type()
        reaction_config = (
            reaction_config_model(**node.config)
            if reaction_config_model is not None
            else node.config
        )
        reaction.set_config(reaction_config)

        output = reaction.execute(ctx.input)
        ctx.set_output(output)

        return node.next
