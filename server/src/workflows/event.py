##
## EPITECH PROJECT, 2026
## CosmArea - workflows module
## File description:
## event file
##

from abc import ABC, abstractmethod
from typing import Any


class WorkflowEvent(ABC):
    @abstractmethod
    def poll(self, config: Any | None = None) -> bool:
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
