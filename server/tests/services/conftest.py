"""Frozen clock for the Timer service tests."""

from datetime import UTC, datetime, timedelta

import pytest

from src.services.timer import clock


class FakeClock:
    def __init__(self, start: datetime) -> None:
        self.current = start

    def __call__(self) -> datetime:
        return self.current

    def advance(self, **delta: float) -> None:
        self.current += timedelta(**delta)


@pytest.fixture
def fake_clock(monkeypatch: pytest.MonkeyPatch) -> FakeClock:
    fake = FakeClock(datetime(2026, 12, 21, 8, 0, tzinfo=UTC))
    monkeypatch.setattr(clock, "now", fake)
    return fake
