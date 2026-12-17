"""Event and reaction types and their configs are checked when a workflow is loaded."""

from .conftest import end, log, refused, start, workflow


def test_unknown_event_type_is_refused() -> None:
    data = workflow({**start(), "event-type": "nope.event"}, end())
    assert refused(data) == "node 'start' uses unknown event type 'nope.event'"
