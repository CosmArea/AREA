##
## EPITECH PROJECT, 2026
## CosmArea - workflows module
## File description:
## checks that expressions only read keys the previous node publishes
##

from collections.abc import Iterator, Mapping
from typing import Any

import jsonata

from .errors import *
from .event import *
from .nodes import *
from .reaction import *
from .validation import links

__all__ = ["check_references"]

# What an expression can read, see ExecutionContext.jsonata_data.
ROOTS = ("input", "secrets", "variables")

# The parts of a JSONata node evaluated with the same data as the node itself. The others (the next
# steps of a path, filters, groups) read inside a value that is only known when the workflow runs.
SAME_DATA = ("lhs", "rhs", "arguments", "expressions", "condition", "then", "_else", "body")

# The keys a node publishes, or None when they are only known when the workflow runs.
type Keys = frozenset[str] | None


def parse(node_id: str, expression: str) -> Any:
    try:
        return jsonata.Jsonata(expression).ast
    except jsonata.JException as err:
        raise WorkflowValidationError(
            f"node '{node_id}' has an invalid expression: {err}"
        ) from None


def paths(tree: Any) -> Iterator[list[Any]]:
    """Yields the steps of every path read from the data given to the expression."""
    if isinstance(tree, (list, tuple)):
        for item in tree:
            yield from paths(item)
    elif getattr(tree, "type", None) == "path":
        first = tree.steps[0]
        if first.type == "name":
            yield tree.steps
        else:
            yield from paths(first)
    elif tree is not None and getattr(tree, "type", None) != "transform":
        for part in SAME_DATA:
            yield from paths(getattr(tree, part, None))
        yield from paths(getattr(tree, "lhs_object", None))


def check_expression(node_id: str, tree: Any, keys: Keys) -> None:
    for first, *rest in paths(tree):
        if first.value not in ROOTS:
            raise WorkflowValidationError(
                f"node '{node_id}' reads unknown name '{first.value}', expected one of: "
                + ", ".join(ROOTS)
            )
        if first.value != "input" or keys is None or not rest or rest[0].type != "name":
            continue
        if rest[0].value not in keys:
            raise WorkflowValidationError(
                f"node '{node_id}' reads input.{rest[0].value}, but the node before it "
                f"publishes: {', '.join(sorted(keys)) or 'nothing'}"
            )


def transform_keys(tree: Any, keys: Keys) -> Keys:
    """The keys a transform publishes: known for an object with literal keys, or its input as is."""
    if tree.type == "block" and tree.expressions:
        return transform_keys(tree.expressions[-1], keys)
    if tree.type == "unary" and tree.value == "{":
        names = [name for name, _ in tree.lhs_object]
        if all(name.type == "string" for name in names):
            return frozenset(name.value for name in names)
    if tree.type == "path" and [step.value for step in tree.steps] == ["input"]:
        return keys
    return None


def check_references(nodes: Mapping[str, WorkflowNode], start: StartControlWorkflowNode) -> None:
    """Follows every branch from the start node, with the keys each node receives."""
    pending: list[tuple[str, Keys]] = [
        (target, WORKFLOW_EVENTS[start.event_type].published_keys()) for target in links(start)
    ]
    while pending:
        node_id, keys = pending.pop()
        node = nodes[node_id]
        if isinstance(node, IfControlWorkflowNode):
            check_expression(node_id, parse(node_id, node.condition), keys)
        elif isinstance(node, TransformWorkflowNode):
            tree = parse(node_id, node.transform)
            check_expression(node_id, tree, keys)
            keys = transform_keys(tree, keys)
        elif isinstance(node, ReactionWorkflowNode):
            keys = WORKFLOW_REACTIONS[node.reaction_type].published_keys()
        pending.extend((target, keys) for target in links(node))
