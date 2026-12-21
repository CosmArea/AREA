"""Action "Issue opened": starts a workflow when an issue is opened on a repository.

It reads the newest issues with the token of the workflow's owner, every 30 seconds. The first
reading only notes the newest issue, so neither saving a workflow nor restarting the server fires
it for issues that were already there. Each new issue then fires once, oldest first.

Published keys: number, title, url, author, labels, is_pull_request, body.

Event key: "owner/repo#number", so an issue never runs the workflow twice, even after a restart.
"""

import time
from collections import deque
from collections.abc import Callable
from typing import Any

from src.oauth import credentials
from src.workflows.event import WorkflowEvent

from . import client as api

CHECK_SECONDS = 30
RETRY_SECONDS = 60


class IssueOpenedConfig(api.Repository):
    include_pull_requests: bool = False


class IssueOpened(WorkflowEvent[IssueOpenedConfig]):
    name = "Issue opened"
    description = "Starts the workflow when an issue is opened on a repository."

    def __init__(self, now: Callable[[], float] = time.monotonic) -> None:
        super().__init__()
        self._now = now
        self._config: IssueOpenedConfig | None = None
        self._next_check = now()
        self._etag: str | None = None
        self._newest: int | None = None
        self._queued: deque[api.Issue] = deque()
        self._current: api.Issue | None = None

    def set_config(self, config: IssueOpenedConfig) -> None:
        self._config = config

    def poll(self) -> bool:
        # Each poll that returns True hands over the next issue, even when the previous one was
        # not fetched (the runner skips an issue it already handled): the queue never gets stuck.
        self._current = None
        if not self._queued and not self._read_new_issues():
            return False
        self._current = self._queued.popleft()
        return True

    def _read_new_issues(self) -> bool:
        """Queues the issues opened since the last reading. False when there are none."""
        if self._config is None or self._now() < self._next_check:
            return False
        self._next_check = self._now() + RETRY_SECONDS  # kept if the call fails
        token = credentials.token("github", "GitHub")
        issues, self._etag = api.client.recent_issues(token, self._config, self._etag)
        self._next_check = self._now() + CHECK_SECONDS
        if issues is None:  # nothing changed
            return False

        newest = max((issue.number for issue in issues), default=0)
        if self._newest is None:
            self._newest = newest
            return False
        fresh = [
            issue
            for issue in issues
            if issue.number > self._newest
            and (self._config.include_pull_requests or issue.pull_request is None)
        ]
        self._newest = max(self._newest, newest)
        self._queued.extend(sorted(fresh, key=lambda issue: issue.number))
        return bool(self._queued)

    def event_key(self) -> str | None:
        if self._config is None or self._current is None:
            return None
        return f"{self._config.full_name}#{self._current.number}"

    def fetch_content(self) -> dict[str, Any] | None:
        issue, self._current = self._current, None
        if issue is None:
            return None
        return {
            "number": issue.number,
            "title": issue.title,
            "url": issue.html_url,
            "author": issue.user.login,
            "labels": [label.name for label in issue.labels],
            "is_pull_request": issue.pull_request is not None,
            "body": issue.body or "",
        }

    @classmethod
    def config_type(cls) -> type[IssueOpenedConfig]:
        return IssueOpenedConfig

    @classmethod
    def published_keys(cls) -> frozenset[str]:
        return frozenset({"number", "title", "url", "author", "labels", "is_pull_request", "body"})
