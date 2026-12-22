"""The GitHub types registered with the server, and the MVP demo workflow run by the real engine."""

import json
from pathlib import Path
from typing import Any

import pytest

from src import services
from src.oauth import credentials
from src.services.github import issue_opened
from src.services.telegram import reaction as telegram_reaction
from src.workflows import Workflow
from src.workflows.event import WORKFLOW_EVENTS
from src.workflows.reaction import WORKFLOW_REACTIONS
from tests.services.telegram.fake_api import FakeBotApi, ok

from .conftest import TOKEN, FakeGitHub, issue

DEMO = Path(__file__).parents[4] / "docs" / "examples" / "github-issue-to-telegram.awkfl"


def test_the_server_registers_the_github_types() -> None:
    events: dict[str, Any] = {}
    reactions: dict[str, Any] = {}
    services.load_all(events, reactions)

    assert "github.issue_opened" in events
    assert "github.create_issue" in reactions


def test_the_demo_workflow_sends_a_telegram_message_per_new_issue(
    github: FakeGitHub, monkeypatch: pytest.MonkeyPatch
) -> None:
    events: dict[str, Any] = {}
    reactions: dict[str, Any] = {}
    services.load_all(events, reactions)
    for name, event in events.items():
        monkeypatch.setitem(WORKFLOW_EVENTS, name, event)
    for name, react in reactions.items():
        monkeypatch.setitem(WORKFLOW_REACTIONS, name, react)
    monkeypatch.setattr(issue_opened, "CHECK_SECONDS", 0)
    telegram = FakeBotApi(lambda method, params: ok({"message_id": 7}))
    monkeypatch.setattr(telegram_reaction, "shared_client", telegram.client)

    workflow = Workflow.from_data(json.loads(DEMO.read_text()))
    github.issues = [issue(1)]
    with credentials.owner_tokens({"github": TOKEN, "telegram": "7"}):
        assert workflow.poll_start() is None  # issue 1 was already there
        github.issues += [issue(2, "Crash on login", ("bug",)), issue(3, "Dark mode")]
        assert workflow.poll_start() is workflow
        workflow.execute()
        assert workflow.poll_start() is workflow
        workflow.execute()

    assert {params["chat_id"] for _, params in telegram.calls} == {7}  # the owner's linked chat
    sent = [params["text"] for _, params in telegram.calls]
    assert sent == [
        "Bug #2: Crash on login https://github.com/team/area/issues/2",
        "New issue #3: Dark mode https://github.com/team/area/issues/3",
    ]
