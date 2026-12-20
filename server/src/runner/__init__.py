"""Runs the saved workflows in the background, with no client open."""

import os

from .loop import Runner

__all__ = ["Runner", "from_env"]


def from_env() -> Runner | None:
    """The runner configured by the RUNNER_* variables, or None when RUNNER_ENABLED is 0."""
    if os.getenv("RUNNER_ENABLED", "1") == "0":
        return None
    return Runner(
        tick_seconds=float(os.getenv("RUNNER_TICK_SECONDS", "5")),
        run_timeout_seconds=float(os.getenv("RUNNER_RUN_TIMEOUT_SECONDS", "60")),
    )
