"""A refused workflow says why, not only that it failed."""

import pytest

from src.workflows import ParseError, Workflow

from .conftest import end, start, workflow


def test_parse_error_message_names_the_cause() -> None:
    with pytest.raises(ParseError, match="unknown next with id 'ghost'"):
        Workflow.from_data(workflow(start("ghost"), end()))
