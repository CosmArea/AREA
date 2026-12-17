"""Structural rules checked when a workflow is loaded (issue #7)."""

from typing import Any

import pytest

from src.workflows import Workflow

from .conftest import cond, end, log, refused, start, workflow


def test_linear_workflow_with_four_reactions_loads() -> None:
    nodes = [log(f"r{i}", f"r{i + 1}") for i in range(1, 4)] + [log("r4")]
    Workflow.from_data(workflow(start("r1"), *nodes, end()))


def test_one_condition_with_two_terminating_branches_loads() -> None:
    Workflow.from_data(
        workflow(start("if"), cond("if", "yes", "no"), log("yes", "ok"), end("ok"), end("no"))
    )


def test_orphan_nodes_stay_allowed() -> None:
    Workflow.from_data(workflow(start(), end(), log("orphan")))


def test_condition_to_a_missing_node_is_refused() -> None:
    message = refused(workflow(start("if"), cond("if", "end", "ghost"), end()))
    assert message == "node 'if' has unknown next with id 'ghost'"


def test_next_to_a_missing_node_is_refused() -> None:
    assert "unknown next with id 'ghost'" in refused(workflow(start("ghost"), end()))


def test_link_to_the_start_node_is_refused() -> None:
    assert (
        refused(workflow(start("r1"), log("r1", "start"))) == "node 'r1' points to the start node"
    )


@pytest.mark.parametrize(
    "node", [log("r1", None), {"id": "t", "type": "transform", "transform": "1"}]
)
def test_node_without_next_is_refused(node: dict[str, Any]) -> None:
    assert refused(workflow(start(node["id"]), node)).endswith("has no next node")


def test_loop_is_refused() -> None:
    message = refused(workflow(start("a"), log("a", "b"), log("b", "a")))
    assert message == "node 'a' is reached more than once (loop or merging branches)"


def test_merging_branches_are_refused() -> None:
    message = refused(workflow(start("if"), cond("if", "end", "end"), end()))
    assert "'end' is reached more than once" in message


def test_two_conditions_are_refused() -> None:
    data = workflow(
        start("if1"),
        cond("if1", "if2", "no1"),
        cond("if2", "yes", "no2"),
        end("yes"),
        end("no1"),
        end("no2"),
    )
    assert refused(data) == "a workflow holds at most one condition, found 2: if1, if2"
