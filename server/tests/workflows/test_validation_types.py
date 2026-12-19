"""Event and reaction types and their configs are checked when a workflow is loaded."""

from .conftest import end, log, refused, start, workflow


def test_unknown_event_type_is_refused() -> None:
    data = workflow({**start(), "event-type": "nope.event"}, end())
    assert refused(data) == "node 'start' uses unknown event type 'nope.event'"


def test_unknown_reaction_type_is_refused() -> None:
    data = workflow(start("r1"), {**log("r1"), "reaction-type": "nope.reaction"}, end())
    assert refused(data) == "node 'r1' uses unknown reaction type 'nope.reaction'"


def test_invalid_event_config_is_refused() -> None:
    message = refused(workflow(start(interval_sec="soon"), end()))
    assert message.startswith("node 'start' has an invalid config:")
    assert "interval_sec" in message


def test_non_positive_interval_is_refused() -> None:
    assert "greater than 0" in refused(workflow(start(interval_sec=-5), end()))
