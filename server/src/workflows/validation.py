##
## EPITECH PROJECT, 2026
## CosmArea - workflows module
## File description:
## structural validation of a parsed workflow
##

from collections.abc import Iterator, Mapping

from .errors import *
from .nodes import *

__all__ = ["validate_graph"]


def links(node: WorkflowNode) -> Iterator[str]:
    """Yields the ids of the nodes that may run right after this one."""
    if isinstance(node, IfControlWorkflowNode):
        yield node.next_true
        yield node.next_false
    elif node.next is not None:
        yield node.next
