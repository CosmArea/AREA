from typing import Any

import pytest
from pydantic import ValidationError

from src.oauth import credentials
from src.services.github.create_issue import CreateIssue, CreateIssueConfig

from .conftest import TOKEN, FakeGitHub


def create(data: Any, **config: Any) -> Any:
    reaction = CreateIssue()
    reaction.set_config(CreateIssueConfig(owner="team", repo="area", **config))
    with credentials.owner_tokens({"github": TOKEN}):
        return reaction.execute(data)


def test_creates_the_configured_issue(github: FakeGitHub) -> None:
    assert create(None, title="Deploy failed", body="See the logs") == {
        "number": 101,
        "url": "https://github.com/team/area/issues/101",
    }
    assert github.created == [{"title": "Deploy failed", "body": "See the logs"}]
    assert github.requests[0].headers["Authorization"] == f"Bearer {TOKEN}"


@pytest.mark.parametrize("data", ["Printer on fire\nFloor 2", {"text": "Printer on fire\nFloor 2"}])
def test_the_input_text_gives_the_title_and_the_body(github: FakeGitHub, data: Any) -> None:
    create(data)

    assert github.created == [{"title": "Printer on fire", "body": "Printer on fire\nFloor 2"}]


def test_a_long_first_line_is_cut_to_256_characters(github: FakeGitHub) -> None:
    create("x" * 300)

    assert len(github.created[0]["title"]) == 256


def test_no_title_is_refused_before_calling_github(github: FakeGitHub) -> None:
    with pytest.raises(ValueError, match="no title"):
        create({"other": 1})
    with pytest.raises(ValidationError):
        CreateIssueConfig(owner="team", repo="area", title="")
    assert github.requests == []


def test_fails_when_the_owner_did_not_connect_github(github: FakeGitHub) -> None:
    reaction = CreateIssue()
    reaction.set_config(CreateIssueConfig(owner="team", repo="area", title="t"))

    with pytest.raises(credentials.NotConnectedError):
        reaction.execute(None)
    assert github.requests == []
