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
