"""A fake Riot API on httpx.MockTransport: no network, no real key."""

import httpx
import pytest

from src.services.riot.client import RiotClient

KEY = "RGAPI-fake-key-for-tests"  # noqa: S105 (not a real key)


class FakeRiot:
    """Records every request and answers with the queued responses or the failure.

    The clock is fake too: a test advances `now` to move past a rate-limit deadline.
    """

    def __init__(self) -> None:
        self.responses: list[httpx.Response] = []
        self.failure: httpx.Response | httpx.HTTPError | None = None
        self.requests: list[httpx.Request] = []
        self.sleeps: list[float] = []
        self.now = 1_000.0

    def client(self) -> RiotClient:
        http = httpx.Client(transport=httpx.MockTransport(self._respond))
        return RiotClient(KEY, http=http, sleep=self.sleeps.append, now=lambda: self.now)

    def _respond(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if isinstance(self.failure, httpx.HTTPError):
            raise self.failure
        if self.failure is not None:
            return self.failure
        if self.responses:
            return self.responses.pop(0)
        return httpx.Response(200, json={"status": "ok"})


@pytest.fixture
def riot() -> FakeRiot:
    return FakeRiot()
