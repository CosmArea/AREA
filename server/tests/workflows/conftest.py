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


def start(next: str = "end", **config: Any) -> Node:
    return {
        "id": "start",
        "type": "control",
        "control": "start",
        "event-type": "builtin.time.interval_elapsed",
        "config": {"interval_sec": 60, **config},
        "next": next,
    }


def end(id: str = "end") -> Node:
    return {"id": id, "type": "control", "control": "end"}


def log(id: str, next: str | None = "end") -> Node:
    return {"id": id, "type": "reaction", "reaction-type": "builtin.logs.new_message", "next": next}


def cond(id: str, yes: str, no: str) -> Node:
    return {
        "id": id,
        "type": "control",
        "control": "if",
        "condition": "true",
        "next_true": yes,
        "next_false": no,
    }


def workflow(*nodes: Node) -> dict[str, Any]:
    return {"workflow": {}, "nodes": list(nodes)}


def refused(data: dict[str, Any]) -> str:
    with pytest.raises(ParseError) as info:
        Workflow.from_data(data)
    assert isinstance(info.value.base, WorkflowValidationError)
    return str(info.value.base)
