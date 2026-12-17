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


def check_links(nodes: Mapping[str, WorkflowNode]) -> None:
    for node in nodes.values():
        needs_next = not isinstance(node, (EndControlWorkflowNode, IfControlWorkflowNode))
        if needs_next and node.next is None:
            raise WorkflowValidationError(f"node '{node.id}' has no next node")
        for target in links(node):
            if target not in nodes:
                raise WorkflowValidationError(
                    f"node '{node.id}' has unknown next with id '{target}'"
                )
            if isinstance(nodes[target], StartControlWorkflowNode):
                raise WorkflowValidationError(f"node '{node.id}' points to the start node")


def reachable(nodes: Mapping[str, WorkflowNode], start: str) -> list[WorkflowNode]:
    """
    Walks the nodes run from the start node. Reaching a node twice means
    two branches merge or the workflow loops, both refused.
    """
    seen: list[WorkflowNode] = []
    pending = [start]
    while pending:
        node = nodes[pending.pop()]
        if node in seen:
            raise WorkflowValidationError(
                f"node '{node.id}' is reached more than once (loop or merging branches)"
            )
        seen.append(node)
        pending.extend(links(node))
    return seen


def validate_graph(nodes: Mapping[str, WorkflowNode], start: StartControlWorkflowNode) -> None:
    """
    Checks the structural rules of a workflow: every link exists, every
    node but end and if has a next node, nothing points to the start node,
    the nodes run form a tree (no loop, branches never merge) and it holds
    at most one condition, so conditions are never nested.
    """
    check_links(nodes)
    conditions = [n.id for n in reachable(nodes, start.id) if isinstance(n, IfControlWorkflowNode)]
    if len(conditions) > 1:
        raise WorkflowValidationError(
            f"a workflow holds at most one condition, found {len(conditions)}: "
            + ", ".join(conditions)
        )
