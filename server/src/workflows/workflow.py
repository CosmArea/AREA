##
## EPITECH PROJECT, 2026
## CosmArea - workflows module
## File description:
## workflow_data file
##

from typing import Any, TextIO, Self
import asyncio
import json
from .execution_context import *
from .errors import *
from .event import *
from .executor import *
from .nodes import *


__all__ = ["Workflow"]


class Workflow:
    __slots__ = {"_data", "_secrets", "_nodes", "_event"}

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._secrets: dict[str, str] = {}
        self._nodes: dict[str, WorkflowNode] = {}
        self._event: WorkflowEvent | None = None

    @classmethod
    def from_file(cls, file: TextIO) -> Self:
        data = json.load(file)
        return cls.from_data(data)

    @classmethod
    def from_data(cls, data: dict[str, Any]) -> Self:
        try:
            return cls._from_data_unsafe(data)
        except Exception as err:
            raise ParseError(err, "failed to parse workflow")

    @property
    def data(self) -> dict[str, Any]:
        return self._data

    @property
    def secrets(self) -> dict[str, str]:
        return self._secrets

    @property
    def nodes(self) -> dict[str, WorkflowNode]:
        return self._nodes

    @property
    def start_node(self) -> StartControlWorkflowNode:
        return self._find_start()

    @property
    def event(self) -> WorkflowEvent:
        if self._event is None:
            start = self._find_start()
            if start is None:
                raise RuntimeError("cannot retrieve event when no start node exists")
            self._event = WORKFLOW_EVENTS[start.event_type].copy()
        return self._event  # NOQA

    def poll_start(self) -> Self | None:
        """
        Determines if the workflow should be
        executed at the current time or not.
        If the workflow should be executed,
        this function returns self. Otherwise,
        None is returned.
        """
        start_node = self._find_start()
        event = WORKFLOW_EVENTS[start_node.event_type]
        return self if event.poll(start_node.config) else None

    def execute(
        self,
        /, *,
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

        ctx, update_ctx = ExecutionContext.create()
        current_node = self.start_node

        for visits in range(execution_limit):
            next_id = executor(current_node, ctx)
            update_ctx()

            if next_id is None:
                break
            current_node = self._nodes[next_id]

        return ctx.input

    async def poll_start_async(self, *args, **kwargs) -> Self | None:
        """
        Asynchronous poll_start() equivalent.
        See documentation for poll_start() for
        more information.
        """
        return await asyncio.to_thread(self.poll_start, *args, **kwargs)

    async def execute_async(self, *args, **kwargs) -> None:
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
                "data": self._data,
                "secrets": self._secrets,
            },
            "nodes": [
                node.to_data()
                for node in
                self._nodes.values()
            ]
        }

    def to_file(self, path: str) -> None:
        """
        Saves the workflow to the file
        specified by the given path.
        The file will be overwritten,
        if possible.
        """
        with open(path, "wt") as file:
            json.dump(self.to_data(), file, indent=2)

    def _find_start(self) -> StartControlWorkflowNode:
        for node in self._nodes.values():
            if not isinstance(node, StartControlWorkflowNode):
                continue
            return node

        raise RuntimeError("missing start node")

    @classmethod
    def _from_data_unsafe(cls, data: dict[str, Any]) -> Self:
        workflow = cls()

        workflow._data = data["workflow"].get("data", {})
        workflow._secrets = data["workflow"].get("secrets", {})

        cls._validate_data(workflow._data)
        cls._validate_secrets(workflow._secrets)

        workflow._nodes = cls._parse_nodes(data["nodes"])

        return workflow

    @classmethod
    def _validate_data(cls, data: dict[str, Any]) -> None:
        if not isinstance(data, dict):
            raise TypeError("workflow.data section must be of type 'dict'")

        for key in data.keys():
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
    def _parse_nodes(cls, data: list[dict]) -> dict[str, WorkflowNode]:
        if not isinstance(data, list):
            raise TypeError("nodes must be of type 'list'")

        result: dict[str, WorkflowNode] = {}
        has_encountered_start = False

        for node_data in data:
            node = WorkflowNode.parse(node_data)
            if node.id in result:
                raise ValueError(f"duplicate node id {node.id !r}")

            if isinstance(node, StartControlWorkflowNode):
                if has_encountered_start:
                    raise ValueError("multiple start nodes in workflow")
                has_encountered_start = True

            result[node.id] = node

        if not has_encountered_start:
            raise ValueError("no start control node in workflow")

        # make sure every next is valid
        for current_node in result.values():
            if current_node.next is None:
                continue

            if not any(current_node.next == node.id for node in result.values()):
                raise ValueError(f"node '{current_node.id}' has unknown next with id '{current_node.next}'")

        return result

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}()"
