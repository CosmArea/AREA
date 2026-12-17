"""Builds small workflows for the engine tests, with the builtin service registered."""

from typing import Any

import pytest

from src.services import builtin
from src.workflows import ParseError, Workflow, WorkflowValidationError
from src.workflows.event import WORKFLOW_EVENTS
from src.workflows.reaction import WORKFLOW_REACTIONS

type Node = dict[str, Any]


@pytest.fixture(autouse=True)
def registries(monkeypatch: pytest.MonkeyPatch) -> None:
    events: dict[str, Any] = {}
    reactions: dict[str, Any] = {}
    builtin.load(events, reactions)
    for name, event in events.items():
        monkeypatch.setitem(WORKFLOW_EVENTS, name, event)
    for name, reaction in reactions.items():
        monkeypatch.setitem(WORKFLOW_REACTIONS, name, reaction)
