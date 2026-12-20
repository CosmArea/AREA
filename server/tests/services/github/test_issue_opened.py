import httpx
import pytest

from src.oauth import credentials
from src.services.github import client as api
from src.services.github.issue_opened import (
    CHECK_SECONDS,
    RETRY_SECONDS,
    IssueOpened,
    IssueOpenedConfig,
)

from .conftest import TOKEN, FakeGitHub, issue


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def watching(clock: Clock, include_pull_requests: bool = False) -> IssueOpened:
    event = IssueOpened(clock)
    event.set_config(
        IssueOpenedConfig(owner="team", repo="area", include_pull_requests=include_pull_requests)
    )
    return event


def later(clock: Clock, event: IssueOpened) -> bool:
    clock.now += CHECK_SECONDS
    with credentials.owner_tokens({"github": TOKEN}):
        return event.poll()


def test_issues_already_there_never_fire(github: FakeGitHub) -> None:
    clock = Clock()
    event = watching(clock)
    github.issues = [issue(1), issue(2)]

    assert later(clock, event) is False
    assert later(clock, event) is False


def test_each_new_issue_fires_once_oldest_first(github: FakeGitHub) -> None:
    clock = Clock()
    event = watching(clock)
    github.issues = [issue(1)]
    later(clock, event)
    github.issues += [issue(2, "Crash on login", ("bug",)), issue(3)]

    assert later(clock, event) is True
    assert event.fetch_content() == {
        "number": 2,
        "title": "Crash on login",
        "url": "https://github.com/team/area/issues/2",
        "author": "alice",
        "labels": ["bug"],
        "is_pull_request": False,
        "body": "",
    }
    with credentials.owner_tokens({"github": TOKEN}):
        assert event.poll() is True  # the second one waits, no new call needed
    assert event.fetch_content()["number"] == 3  # type: ignore[index]
    assert later(clock, event) is False


def test_pull_requests_fire_only_when_asked(github: FakeGitHub) -> None:
    clock = Clock()
    issues_only, with_prs = watching(clock), watching(clock, include_pull_requests=True)
    for event in (issues_only, with_prs):
        github.issues = [issue(1)]
        later(clock, event)
        github.issues = [issue(1), issue(2, pr=True)]

        assert later(clock, event) is (event is with_prs)


def test_reads_github_at_most_every_30_seconds(github: FakeGitHub) -> None:
    clock = Clock()
    event = watching(clock)
    later(clock, event)
    with credentials.owner_tokens({"github": TOKEN}):
        event.poll()
        event.poll()

    assert len(github.requests) == 1


def test_fails_when_the_owner_did_not_connect_github(github: FakeGitHub) -> None:
    clock = Clock()
    event = watching(clock)
    clock.now += CHECK_SECONDS

    with pytest.raises(credentials.NotConnectedError, match="GitHub is not connected"):
        event.poll()
    assert github.requests == []


def test_a_failed_call_is_retried_later_without_losing_issues(github: FakeGitHub) -> None:
    clock = Clock()
    event = watching(clock)
    github.issues = [issue(1)]
    later(clock, event)
    github.issues.append(issue(2))
    github.failure = httpx.Response(502)

    with pytest.raises(api.GitHubError):
        later(clock, event)
    github.failure = None
    clock.now += RETRY_SECONDS - CHECK_SECONDS
    assert later(clock, event) is True
    assert event.fetch_content()["number"] == 2  # type: ignore[index]


def test_the_event_key_names_the_repository_and_the_issue(github: FakeGitHub) -> None:
    clock = Clock()
    event = watching(clock)
    later(clock, event)
    github.issues = [issue(7)]

    assert later(clock, event) is True
    assert event.event_key() == "team/area#7"
    event.fetch_content()
    assert event.event_key() is None


def test_an_issue_skipped_by_the_runner_does_not_block_the_next_ones(github: FakeGitHub) -> None:
    clock = Clock()
    event = watching(clock)
    later(clock, event)
    github.issues = [issue(1), issue(2)]

    assert later(clock, event) is True
    assert event.event_key() == "team/area#1"
    # Already handled: the runner skips it without calling fetch_content().
    with credentials.owner_tokens({"github": TOKEN}):
        assert event.poll() is True
    assert event.event_key() == "team/area#2"
    assert event.fetch_content()["number"] == 2  # type: ignore[index]
