"""Structural rules checked when a workflow is loaded (issue #7)."""

from typing import Any

import pytest

from src.workflows import Workflow

from .conftest import cond, end, log, refused, start, workflow


def test_linear_workflow_with_four_reactions_loads() -> None:
    nodes = [log(f"r{i}", f"r{i + 1}") for i in range(1, 4)] + [log("r4")]
    Workflow.from_data(workflow(start("r1"), *nodes, end()))
