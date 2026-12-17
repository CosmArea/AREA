"""Timer workflows end to end: .awkfl file, engine registries, poll loop, nodes, reaction."""

from pathlib import Path
from typing import Any

import pytest

from src.services import timer
from src.workflows import Workflow
from src.workflows.event import WORKFLOW_EVENTS
from src.workflows.reaction import WORKFLOW_REACTIONS, WorkflowReaction

from .conftest import FakeClock

WORKFLOWS = Path(__file__).parent / "workflows"
RECORDED: list[Any] = []


class RecordReaction(WorkflowReaction):
    def execute(self, data: Any | None) -> Any | None:
        RECORDED.append(data)
        return data


@pytest.fixture(autouse=True)
def registries(monkeypatch: pytest.MonkeyPatch) -> None:
    events: dict[str, Any] = {}
    reactions: dict[str, Any] = {"test.record": RecordReaction}
    timer.load(events, reactions)
    for name, event in events.items():
        monkeypatch.setitem(WORKFLOW_EVENTS, name, event)
    for name, reaction in reactions.items():
        monkeypatch.setitem(WORKFLOW_REACTIONS, name, reaction)
    RECORDED.clear()


def run_for(workflow: Workflow, clock: FakeClock, minutes: int) -> None:
    """Scheduler loop: poll every minute, execute when the event fires."""
    for _ in range(minutes):
        clock.advance(minutes=1)
        if workflow.poll_start() is not None:
            workflow.execute()


def load(name: str) -> Workflow:
    with open(WORKFLOWS / name) as file:
        return Workflow.from_file(file)


def test_daily_workflow_runs_once_a_day_through_every_node(fake_clock: FakeClock) -> None:
    workflow = load("timer_daily.awkfl")  # 09:00 in Paris, trigger at 09:30
    run_for(workflow, fake_clock, minutes=2 * 24 * 60)
    assert RECORDED == [
        {"message": "Good morning, it is 09:30 on 2026-12-21"},
        {"message": "Good morning, it is 09:30 on 2026-12-22"},
    ]


def test_interval_workflow_runs_once_per_interval(fake_clock: FakeClock) -> None:
    workflow = load("timer_interval.awkfl")
    run_for(workflow, fake_clock, minutes=60)
    assert [data["fired_at"][11:16] for data in RECORDED] == ["08:15", "08:30", "08:45", "09:00"]
    assert all(data["interval_seconds"] == 900 for data in RECORDED)
