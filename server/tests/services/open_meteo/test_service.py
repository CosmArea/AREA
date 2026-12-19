"""The Open-Meteo types registered with the server, run by the real engine."""

from typing import Any

import pytest

from src import services
from src.services.open_meteo import threshold
from src.workflows import Workflow
from src.workflows.event import WORKFLOW_EVENTS
from src.workflows.reaction import WORKFLOW_REACTIONS

from .conftest import FakeOpenMeteo

PLACE = {"latitude": 48.58, "longitude": 7.75}
FROST_ALERT = {
    "workflow": {},
    "nodes": [
        {
            "id": "start",
            "type": "control",
            "control": "start",
            "event-type": "open_meteo.temperature_threshold",
            "config": {**PLACE, "direction": "below", "threshold": 0},
            "next": "forecast",
        },
        {
            "id": "forecast",
            "type": "reaction",
            "reaction-type": "open_meteo.weather_forecast",
            "config": {**PLACE, "day": "tomorrow"},
            "next": "message",
        },
        {
            "id": "message",
            "type": "transform",
            "transform": "{'text': 'Frost! ' & input.text}",
            "next": "end",
        },
        {"id": "end", "type": "control", "control": "end"},
    ],
}


def test_a_frost_alert_runs_through_the_engine(
    open_meteo: FakeOpenMeteo, monkeypatch: pytest.MonkeyPatch
) -> None:
    events: dict[str, Any] = {}
    reactions: dict[str, Any] = {}
    services.load_all(events, reactions)
    for name, event in events.items():
        monkeypatch.setitem(WORKFLOW_EVENTS, name, event)
    for name, reaction in reactions.items():
        monkeypatch.setitem(WORKFLOW_REACTIONS, name, reaction)
    monkeypatch.setattr(threshold, "CHECK_SECONDS", 0)
    open_meteo.temperatures = [1, -1]

    workflow = Workflow.from_data(FROST_ALERT)
    assert workflow.poll_start() is None
    assert workflow.poll_start() is workflow
    assert workflow.execute() == {
        "text": "Frost! Weather on 2026-12-22: 5 to 10.4 °C, 40% chance of rain"
    }
