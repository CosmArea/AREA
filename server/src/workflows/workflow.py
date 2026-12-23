##
## EPITECH PROJECT, 2026
## CosmArea - workflows module
## File description:
## workflow_data file
##

import asyncio
import json
from collections.abc import Mapping
from copy import deepcopy
from typing import Any, Self, TextIO

from .errors import *
from .event import *
from .execution_context import *
from .executor import *
from .nodes import *
from .references import *
from .registered import *
from .validation import *

__all__ = ["Workflow", "resolve_for_save"]


class Workflow:
    __slots__ = {"_data", "_secrets", "_nodes", "_event", "_start_node"}

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._secrets: dict[str, str] = {}
        self._nodes: dict[str, WorkflowNode] = {}
        self._event: WorkflowEvent[Any] | None = None
        self._start_node: StartControlWorkflowNode | None = None

    @classmethod
    def from_file(cls, file: TextIO) -> Self:
        data = json.load(file)
        return cls.from_data(data)

    @classmethod
    def from_data(cls, data: dict[str, Any]) -> Self:
        try:
            return cls._from_data_unsafe(data)
        except Exception as err:
            raise ParseError(err, "failed to parse workflow") from None

    @property
    def data(self) -> Mapping[str, Any]:
        return self._data

    @data.setter
    def data(self, value: dict[str, Any]) -> None:
        self._validate_data(value)
        self._data = value

    @property
    def secrets(self) -> Mapping[str, str]:
        return self._secrets

    @secrets.setter
    def secrets(self, value: dict[str, str]) -> None:
        self._validate_secrets(value)
        self._secrets = value

    @property
    def nodes(self) -> Mapping[str, WorkflowNode]:
        return self._nodes

    @property
    def start_node(self) -> StartControlWorkflowNode:
        if self._start_node is None:
            raise RuntimeError("attempted to retrieve start node when no start node is defined")
        return self._start_node

    @property
    def event(self) -> WorkflowEvent[Any]:
        if self._event is None:
            raise RuntimeError("attempted to retrieve event when no event is defined")
        return self._event

    def poll_start(self) -> Self | None:
        """
        Determines if the workflow should be
        executed at the current time or not.
        If the workflow should be executed,
        this function returns self. Otherwise,
        None is returned.
        """
        return self if self.event.poll() else None

    def execute(
        self,
        /,
        *,
        execution_limit: int = 1024,
        executor: NodeExecutor | None = None,
    ) -> Any:
        """
        Executes the workflow and returns the
        data returned by the node that was last
        executed.

        If the limit isn't exceeded, this data
        will always come from an End Control
        node, though this shouldn't be taken
        for granted: if the limit is reached,
        the current held data is returned as-is.
        """
        executor = executor if executor is not None else NodeRunner()

        ctx, update_ctx = ExecutionContext.create(self.event)
        current_node: WorkflowNode = self.start_node

        for _ in range(execution_limit):
            next_id = executor(current_node, ctx)
            update_ctx()

            if next_id is None:
                break
            current_node = self._nodes[next_id]

        return ctx.input

    async def poll_start_async(self, *args: Any, **kwargs: Any) -> Self | None:
        """
        Asynchronous poll_start() equivalent.
        See documentation for poll_start() for
        more information.
        """
        return await asyncio.to_thread(self.poll_start, *args, **kwargs)

    async def execute_async(self, *args: Any, **kwargs: Any) -> Any:
        """
        Asynchronous execute() equivalent.
        See documentation for execute() for
        more information.
        """
        return await asyncio.to_thread(self.execute, *args, **kwargs)

    def to_data(self) -> dict[str, Any]:
        """
        Creates a JSON-compatible python
        object that represents the workflow
        fully.
        """
        return {
            "workflow": {
                "data": self.data,
                "secrets": self.secrets,
            },
            "nodes": [node.to_data() for node in self.nodes.values()],
        }

    def to_file(self, path: str) -> None:
        """
        Saves the workflow to the file
        specified by the given path.
        The file will be overwritten,
        if possible.
        """
        with open(path, "w") as file:
            json.dump(self.to_data(), file, indent=2)

    @classmethod
    def _from_data_unsafe(cls, data: dict[str, Any]) -> Self:
        workflow = cls()

        workflow.data = data["workflow"].get("data", {})
        workflow.secrets = data["workflow"].get("secrets", {})

        start_node, workflow._nodes = cls._parse_nodes(data["nodes"])
        check_reactions(workflow._nodes)
        workflow._event = load_event(start_node)
        check_references(workflow._nodes, start_node)
        workflow._start_node = start_node

        return workflow

    @classmethod
    def _validate_data(cls, data: dict[str, Any]) -> None:
        if not isinstance(data, dict):
            raise TypeError("workflow.data section must be of type 'dict'")

        for key in data:
            if not isinstance(key, str):
                raise TypeError("key in workflow.data must be of type 'str'")

    @classmethod
    def _validate_secrets(cls, data: dict[str, str]) -> None:
        if not isinstance(data, dict):
            raise TypeError("workflow.secrets section must be of type 'dict'")

        for key, value in data.items():
            if not isinstance(key, str):
                raise TypeError("key in workflow.secrets must be of type 'str'")
            if not isinstance(value, str):
                raise TypeError("workflow.secrets.<key> must be of type 'str'")

    @classmethod
    def _parse_nodes(
        cls, data: list[dict[str, Any]]
    ) -> tuple[StartControlWorkflowNode, dict[str, WorkflowNode]]:
        if not isinstance(data, list):
            raise TypeError("nodes must be of type 'list'")

        result: dict[str, WorkflowNode] = {}
        start_node: StartControlWorkflowNode | None = None

        for node_data in data:
            node = WorkflowNode.parse(node_data)
            if node.id in result:
                raise ValueError(f"duplicate node id {node.id!r}")

            if isinstance(node, StartControlWorkflowNode):
                if start_node is not None:
                    raise ValueError("multiple start nodes in workflow")
                start_node = node

            result[node.id] = node

        if start_node is None:
            raise ValueError("missing start control node in workflow")

        validate_graph(result, start_node)
        return start_node, result

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}()"


def _trigger(definition: dict[str, Any]) -> tuple[str, dict[str, Any]] | None:
    """The (event-type, config) of a definition's start node, None when there is none."""
    for node in definition.get("nodes", []):
        if node.get("control") == "start":
            event_type = node.get("event-type")
            config = node.get("config")
            if isinstance(event_type, str) and isinstance(config, dict):
                return event_type, config
    return None


async def resolve_for_save(
    workflow: Workflow,
    definition: dict[str, Any],
    stored_definition: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Returns the definition to store, with the trigger's config resolved at save time.

    Calls the event's resolve_config hook in a thread (it may do network I/O, like
    poll_start_async), passing the config currently stored when the trigger is the same
    event type, so the event can avoid resolving again when nothing changed. Returns
    the very same definition object when the event keeps its config, so services that
    do not resolve anything store their definition exactly as submitted. Only a trigger
    whose config actually changes gets a patched copy.
    """
    start = workflow.start_node
    stored_config: dict[str, Any] | None = None
    if stored_definition is not None:
        stored_trigger = _trigger(stored_definition)
        if stored_trigger is not None and stored_trigger[0] == start.event_type:
            stored_config = stored_trigger[1]
    resolved = await asyncio.to_thread(workflow.event.resolve_config, start.config, stored_config)
    if resolved == start.config:
        return definition
    patched = deepcopy(definition)
    for node in patched.get("nodes", []):
        if node.get("id") == start.id:
            node["config"] = resolved
    return patched
