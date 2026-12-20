"""Action "Issue opened": starts a workflow when an issue is opened on a repository.

It reads the newest issues with the token of the workflow's owner, every 30 seconds. The first
reading only notes the newest issue, so neither saving a workflow nor restarting the server fires
it for issues that were already there. Each new issue then fires once, oldest first.

Published keys: number, title, url, author, labels, is_pull_request, body.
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
    def __init__(self, now: Callable[[], float] = time.monotonic) -> None:
        super().__init__()
        self._now = now
        self._config: IssueOpenedConfig | None = None
        self._next_check = now()
        self._etag: str | None = None
        self._newest: int | None = None
        self._pending: deque[api.Issue] = deque()

    def set_config(self, config: IssueOpenedConfig) -> None:
        self._config = config

    def poll(self) -> bool:
        if self._config is None:
            return False
        if self._pending:
            return True
        if self._now() < self._next_check:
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
        self._pending.extend(sorted(fresh, key=lambda issue: issue.number))
        return bool(self._pending)

    def fetch_content(self) -> dict[str, Any] | None:
        if not self._pending:
            return None
        issue = self._pending.popleft()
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
