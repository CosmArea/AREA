"""GitHub service: the user connects their account with OAuth2 (src/oauth), and the nodes act
with that account's token."""

from typing import Any

from src.workflows.event import WorkflowEvent
from src.workflows.reaction import WorkflowReaction

from .create_issue import CreateIssue
from .issue_opened import IssueOpened

__all__ = ["load"]


def load(
    workflow_events: dict[str, type[WorkflowEvent[Any]]],
    workflow_reactions: dict[str, type[WorkflowReaction[Any]]],
) -> None:
    workflow_events["github.issue_opened"] = IssueOpened
    workflow_reactions["github.create_issue"] = CreateIssue
