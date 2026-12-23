##
## EPITECH PROJECT, 2026
## CosmArea - workflows module
## File description:
## event interface
##

from abc import ABC, abstractmethod
from typing import Any, ClassVar

from pydantic import BaseModel

__all__ = ["WorkflowEvent", "WORKFLOW_EVENTS"]


class WorkflowEvent[T: BaseModel | dict[str, Any] = dict[str, Any]](ABC):
    # Shown to users by the clients, through GET /about.json. Every registered type sets both.
    name: ClassVar[str] = ""  # e.g. "Issue opened"
    description: ClassVar[str] = ""  # one sentence: what the Action does

    def __init__(self) -> None:
        """
        Note: the constructor for all
        workflow reactions *must* be
        able to take no arguments.
        """
        return

    @abstractmethod
    def poll(self) -> bool:
        """
        Polls the event to determine if
        a workflow should be triggered
        or not.
        Returns True if the workflow
        should be triggered, and false
        if not.
        """
        raise NotImplementedError

    @abstractmethod
    def fetch_content(self) -> Any | None:
        """
        Retrieves the content of the
        last triggered event (if any).
        This function will not get called
        by the workflow engine unless a
        poll() returns True (i.e. the
        event was triggered).
        """
        raise NotImplementedError

    def event_key(self) -> str | None:
        """
        Returns a stable identity for the event
        that the last poll() triggered on, e.g.
        the service's own id for it, or
        src.runner.dedup.hash_event_key() of
        the fields that make it unique.
        The runner stores it and never runs the
        workflow twice for the same key, even
        after a server restart.
        None (the default) means the event
        cannot fire twice for one occurrence
        (a timer tick): nothing is stored.
        Called after a poll() that returned
        True, before fetch_content(). When the
        key was already handled, fetch_content()
        is not called: the next poll() that
        returns True must replace the event.
        """
        return None

    def set_config(self, config: T) -> None:
        """
        Sets the config of self to the
        specified one. This method is
        guaranteed to be called before
        `poll` and `fetch_content`.
        """
        return

    def resolve_config(
        self, config: dict[str, Any], stored: dict[str, Any] | None
    ) -> dict[str, Any]:
        """
        Called at save time with the trigger's submitted config and, on a replace, the
        config currently stored (None on a create). Returns the config to store in the
        definition. The default keeps the submitted one unchanged, so services that do
        not override this store their definition exactly as submitted.

        Services that resolve something when the workflow is saved (a Riot ID to a
        puuid) override this: they compare with `stored` to avoid resolving again when
        nothing changed (a toggle or a rename must not need the third-party API), and
        may raise WorkflowValidationError to refuse the save with a clear message. It
        may do network I/O: the save path runs it in a thread, like poll_start_async.
        It is only called on save, never when the workflow runs.
        """
        return config

    @classmethod
    def config_type(cls) -> type[T]:
        """
        Returns a pydantic model that describes
        the expected config format. If the config
        is in no particular format, overriding this
        method is not necessary.
        """
        return dict  # type: ignore[return-value]

    @classmethod
    def published_keys(cls) -> frozenset[str] | None:
        """
        Returns the keys of the object this event
        outputs. Expressions of the next node may only
        read these. None means that the keys are only
        known when the workflow runs: nothing is checked.
        """
        return None


WORKFLOW_EVENTS: dict[str, type[WorkflowEvent[Any]]] = {}
