"""The save-time config resolution hook: resolve_config on the event, resolve_for_save."""

from typing import Any

import pytest

from src.workflows import Workflow, resolve_for_save
from src.workflows.errors import WorkflowValidationError
from src.workflows.event import WORKFLOW_EVENTS, WorkflowEvent

from .conftest import end, workflow

pytestmark = pytest.mark.anyio


class _NoopEvent(WorkflowEvent[dict[str, Any]]):
    def poll(self) -> bool:
        return False

    def fetch_content(self) -> Any | None:
        return None


class _ResolvingEvent(WorkflowEvent[dict[str, Any]]):
    def poll(self) -> bool:
        return False

    def fetch_content(self) -> Any | None:
        return None

    def resolve_config(
        self, config: dict[str, Any], stored: dict[str, Any] | None
    ) -> dict[str, Any]:
        return {**config, "puuid": "resolved-puuid"}


class _RefusingEvent(WorkflowEvent[dict[str, Any]]):
    def poll(self) -> bool:
        return False

    def fetch_content(self) -> Any | None:
        return None

    def resolve_config(
        self, config: dict[str, Any], stored: dict[str, Any] | None
    ) -> dict[str, Any]:
        raise WorkflowValidationError("this Riot ID does not exist")


class _StoredAwareEvent(WorkflowEvent[dict[str, Any]]):
    def poll(self) -> bool:
        return False

    def fetch_content(self) -> Any | None:
        return None

    def resolve_config(
        self, config: dict[str, Any], stored: dict[str, Any] | None
    ) -> dict[str, Any]:
        return {**config, "stored": stored}


def _definition(event_type: str, config: dict[str, Any]) -> dict[str, Any]:
    return workflow(
        {
            "id": "start",
            "type": "control",
            "control": "start",
            "event-type": event_type,
            "config": config,
            "next": "end",
        },
        end(),
    )


@pytest.fixture(autouse=True)
def _register(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(WORKFLOW_EVENTS, "test.noop", _NoopEvent)
    monkeypatch.setitem(WORKFLOW_EVENTS, "test.resolving", _ResolvingEvent)
    monkeypatch.setitem(WORKFLOW_EVENTS, "test.refusing", _RefusingEvent)
    monkeypatch.setitem(WORKFLOW_EVENTS, "test.stored", _StoredAwareEvent)


async def test_an_event_that_does_not_resolve_keeps_the_definition() -> None:
    definition = _definition("test.noop", {"interval_sec": 60})
    stored = await resolve_for_save(Workflow.from_data(definition), definition)

    assert stored is definition  # the very same object: nothing is rewritten
    assert stored["nodes"][0]["config"] == {"interval_sec": 60}


async def test_a_resolving_event_stores_the_resolved_config() -> None:
    definition = _definition("test.resolving", {"riot_id": "Name#TAG"})
    stored = await resolve_for_save(Workflow.from_data(definition), definition)

    assert stored is not definition
    assert stored["nodes"][0]["config"] == {"riot_id": "Name#TAG", "puuid": "resolved-puuid"}
    # the submitted definition is left untouched
    assert "puuid" not in definition["nodes"][0]["config"]


async def test_a_resolution_error_refuses_the_save() -> None:
    definition = _definition("test.refusing", {"riot_id": "Ghost#TAG"})
    with pytest.raises(WorkflowValidationError, match="does not exist"):
        await resolve_for_save(Workflow.from_data(definition), definition)


async def test_the_stored_config_is_passed_when_the_trigger_is_the_same() -> None:
    definition = _definition("test.stored", {"riot_id": "Name#TAG"})
    stored_definition = _definition("test.stored", {"riot_id": "Name#TAG", "puuid": "old"})
    stored = await resolve_for_save(Workflow.from_data(definition), definition, stored_definition)
    assert stored["nodes"][0]["config"]["stored"] == {"riot_id": "Name#TAG", "puuid": "old"}


async def test_the_stored_config_is_not_passed_when_the_trigger_changed() -> None:
    definition = _definition("test.stored", {"riot_id": "Name#TAG"})
    other_type = _definition("test.noop", {"riot_id": "Name#TAG", "puuid": "old"})
    stored = await resolve_for_save(Workflow.from_data(definition), definition, other_type)
    assert stored["nodes"][0]["config"]["stored"] is None


async def test_no_stored_config_on_a_create() -> None:
    definition = _definition("test.stored", {"riot_id": "Name#TAG"})
    stored = await resolve_for_save(Workflow.from_data(definition), definition)
    assert stored["nodes"][0]["config"]["stored"] is None
