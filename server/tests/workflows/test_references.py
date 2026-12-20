"""Expressions may only read what the node before them publishes (issue #7)."""

from typing import Any

import pytest

from src.workflows import Workflow
from src.workflows.reaction import WORKFLOW_REACTIONS, WorkflowReaction

from .conftest import cond, end, log, refused, start, workflow


def transform(id: str, expression: str, next: str = "end") -> dict[str, Any]:
    return {"id": id, "type": "transform", "transform": expression, "next": next}


def after_start(expression: str) -> dict[str, Any]:
    """A transform right after the builtin interval event."""
    return workflow(start("t"), transform("t", expression), end())


@pytest.mark.parametrize(
    "expression",
    [
        "input",
        "input.interval_sec",
        "{'text': 'every ' & $string(input.interval_sec)}",
        "($x := input; $x.anything)",
        "$map([1, 2], function($v) { $v + input.interval_sec })",
        "input[interval_sec > 3].event_time",
        "variables.name & secrets.token",
        "input.interval_sec.below.the.first.level",
        "{'input': 1}",
    ],
)
def test_declared_references_load(expression: str) -> None:
    Workflow.from_data(after_start(expression))


@pytest.mark.parametrize(
    "expression",
    [
        "input.subject",
        "{'text': 'x' & input.subject}",
        "$uppercase(input.subject)",
        "input.interval_sec > 3 ? 'ok' : input.subject",
        "($x := input.subject; $x)",
        "function($v) { input.subject }",
        "[1, input.subject]",
        "input.`subject`",
    ],
)
def test_an_undeclared_key_is_refused(expression: str) -> None:
    assert refused(after_start(expression)) == (
        "node 't' reads input.subject, but the node before it publishes: event_time, interval_sec"
    )


def test_an_undeclared_key_in_a_condition_is_refused() -> None:
    condition = {**cond("if", "yes", "no"), "condition": "input.subject = 'x'"}
    assert "node 'if' reads input.subject" in refused(
        workflow(start("if"), condition, end("yes"), end("no"))
    )


def test_a_name_outside_the_data_is_refused() -> None:
    assert refused(after_start("interval_sec > 3")) == (
        "node 't' reads unknown name 'interval_sec', expected one of: input, secrets, variables"
    )


def test_an_invalid_expression_is_refused() -> None:
    assert "node 't' has an invalid expression" in refused(after_start("input.("))


def test_a_condition_passes_its_input_on_to_both_branches() -> None:
    nodes = [cond("if", "a", "b"), transform("a", "input.event_time", "ok"), end("ok"), end("no")]
    Workflow.from_data(workflow(start("if"), *nodes, transform("b", "input.event_time", "no")))
    assert "node 'b' reads input.ghost" in refused(
        workflow(start("if"), *nodes, transform("b", "input.ghost", "no"))
    )


def test_a_transform_publishes_the_keys_of_its_object() -> None:
    first = transform("t", "{'text': input.interval_sec}", "u")
    Workflow.from_data(workflow(start("t"), first, transform("u", "input.text"), end()))
    assert refused(workflow(start("t"), first, transform("u", "input.interval_sec"), end())) == (
        "node 'u' reads input.interval_sec, but the node before it publishes: text"
    )


def test_keys_known_only_at_run_time_are_not_checked() -> None:
    computed = transform("t", "{$string(input.interval_sec): 1}", "u")
    Workflow.from_data(workflow(start("t"), computed, transform("u", "input.any"), end()))
    Workflow.from_data(workflow(start("r"), log("r", "t"), transform("t", "input.any"), end()))


def test_a_reaction_publishes_its_own_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    class Publish(WorkflowReaction):
        def execute(self, data: Any | None) -> Any | None:
            return {"message_id": 1}

        @classmethod
        def published_keys(cls) -> frozenset[str]:
            return frozenset({"message_id"})

    monkeypatch.setitem(WORKFLOW_REACTIONS, "test.publish", Publish)
    send = {**log("r", "t"), "reaction-type": "test.publish"}
    Workflow.from_data(workflow(start("r"), send, transform("t", "input.message_id"), end()))
    assert "publishes: message_id" in refused(
        workflow(start("r"), send, transform("t", "input.interval_sec"), end())
    )
