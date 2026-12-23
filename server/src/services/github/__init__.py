"""GitHub service: the user connects their account with OAuth2 (src/oauth), and the nodes act
with that account's token."""

from typing import Any

from src.oauth.connection import OAuth2Connection
from src.services.info import ServiceInfo
from src.workflows.event import WorkflowEvent
from src.workflows.reaction import WorkflowReaction

from .create_issue import CreateIssue
from .issue_opened import IssueOpened

__all__ = ["INFO", "load"]


INFO = ServiceInfo(
    slug="github",
    name="GitHub",
    description="Issues of your repositories, with your GitHub account.",
    color="#24292F",
    icon="github",
    connection=OAuth2Connection("github"),
)


def load(
    workflow_events: dict[str, type[WorkflowEvent[Any]]],
    workflow_reactions: dict[str, type[WorkflowReaction[Any]]],
) -> None:
    workflow_events["github.issue_opened"] = IssueOpened
    workflow_reactions["github.create_issue"] = CreateIssue
