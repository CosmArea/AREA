##
## EPITECH PROJECT, 2026
## CosmArea - workflows module
## File description:
## checks node types and configs against the registries
##

from collections.abc import Mapping
from typing import Any

from pydantic import ValidationError

from .errors import *
from .event import *
from .nodes import *
from .reaction import *

__all__ = ["load_event", "check_reactions"]


def configured[T: WorkflowEvent[Any] | WorkflowReaction[Any]](
    node_id: str, kind: str, registry: Mapping[str, type[T]], name: str, config: dict[str, Any]
) -> T:
    """Builds a registered event or reaction and applies its config, refusing either if wrong."""
    if name not in registry:
        raise WorkflowValidationError(f"node '{node_id}' uses unknown {kind} type '{name}'")
    instance = registry[name]()
    try:
        instance.set_config(instance.config_type()(**config))
    except (ValidationError, TypeError, ValueError) as err:
        raise WorkflowValidationError(f"node '{node_id}' has an invalid config: {err}") from None
    return instance


def load_event(start: StartControlWorkflowNode) -> WorkflowEvent[Any]:
    return configured(start.id, "event", WORKFLOW_EVENTS, start.event_type, start.config)


def check_reactions(nodes: Mapping[str, WorkflowNode]) -> None:
    for node in nodes.values():
        if isinstance(node, ReactionWorkflowNode):
            configured(node.id, "reaction", WORKFLOW_REACTIONS, node.reaction_type, node.config)
