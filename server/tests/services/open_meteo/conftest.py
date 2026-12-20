"""A fake Open-Meteo on httpx.MockTransport: no network."""

from typing import Any

import httpx
import pytest

from src.services.open_meteo import client as api


class FakeOpenMeteo:
    """Answers with the temperatures and the body set by the test, and records every query."""

    def __init__(self) -> None:
        self.temperatures: list[float] = []
        self.daily: dict[str, Any] = {
            "time": ["2026-12-21", "2026-12-22"],
            "temperature_2m_max": [11.9, 10.4],
            "temperature_2m_min": [4.5, 5.0],
            "precipitation_probability_max": [100, 40],
        }
        self.failure: httpx.Response | httpx.HTTPError | None = None
        self.queries: list[dict[str, str]] = []

    def answer(self, request: httpx.Request) -> httpx.Response:
        self.queries.append(dict(request.url.params))
        if isinstance(self.failure, httpx.HTTPError):
            raise self.failure
        if self.failure is not None:
            return self.failure
        if "current" not in request.url.params:
            return httpx.Response(200, json={"daily": self.daily})
        current = {"time": "2026-12-21T09:00", "temperature_2m": self.temperatures.pop(0)}
        return httpx.Response(200, json={"current": current})


@pytest.fixture
def open_meteo(monkeypatch: pytest.MonkeyPatch) -> FakeOpenMeteo:
    fake = FakeOpenMeteo()
    http = httpx.Client(transport=httpx.MockTransport(fake.answer))
    monkeypatch.setattr(api, "client", api.OpenMeteoClient(http))
    return fake
