"""Every service package is registered by load_all, so its actions can be saved in a workflow."""

from typing import Any

from src import services


def test_load_all_registers_the_timer_actions() -> None:
    events: dict[str, Any] = {}
    reactions: dict[str, Any] = {}
    services.load_all(events, reactions)

    assert {"timer.every_interval", "timer.daily_at"} <= events.keys()
