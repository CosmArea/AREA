"""A fake GitHub REST API on httpx.MockTransport: no network, no real token."""

import json
from typing import Any

import httpx
import pytest

from src.services.github import client as api

TOKEN = "gho_fake_token_for_tests"  # noqa: S105 (not a real token)


def issue(
    number: int, title: str = "", labels: tuple[str, ...] = (), pr: bool = False
) -> dict[str, Any]:
    return {
        "number": number,
        "title": title or f"Issue {number}",
        "html_url": f"https://github.com/team/area/issues/{number}",
        "body": None,
        "user": {"login": "alice"},
        "labels": [{"name": name} for name in labels],
        **({"pull_request": {"url": "..."}} if pr else {}),
    }


class FakeGitHub:
    """Answers with the issues set by the test (newest first) and records every request."""

    def __init__(self) -> None:
        self.issues: list[dict[str, Any]] = []
        self.failure: httpx.Response | httpx.HTTPError | None = None
        self.requests: list[httpx.Request] = []
        self.created: list[dict[str, Any]] = []

    def answer(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if isinstance(self.failure, httpx.HTTPError):
            raise self.failure
        if self.failure is not None:
            return self.failure
        if request.method == "POST":
            sent = json.loads(request.content)
            self.created.append(sent)
            return httpx.Response(201, json=issue(100 + len(self.created), sent["title"]))
        etag = f'"{len(self.issues)}"'
        if request.headers.get("If-None-Match") == etag:
            return httpx.Response(304)
        newest_first = sorted(self.issues, key=lambda item: -item["number"])
        return httpx.Response(200, json=newest_first, headers={"ETag": etag})


@pytest.fixture
def github(monkeypatch: pytest.MonkeyPatch) -> FakeGitHub:
    fake = FakeGitHub()
    monkeypatch.setattr(
        api, "client", api.GitHubClient(httpx.Client(transport=httpx.MockTransport(fake.answer)))
    )
    return fake
