"""REAction "Create issue": opens an issue on a repository, as the workflow's owner.

Node config:
- owner, repo (required): the repository.
- title (optional): the issue title. Without it, the node's input gives it: a string, or the
  "title" or "text" key of an object. Its first line becomes the title (256 characters at most)
  and the whole text the body.
- body (optional): the issue body.

Published keys: number, url.
"""

from typing import Any

from pydantic import Field

from src.oauth import credentials
from src.workflows.reaction import WorkflowReaction

from . import client as api

MAX_TITLE = 256


class CreateIssueConfig(api.Repository):
    title: str | None = Field(default=None, min_length=1, max_length=MAX_TITLE)
    body: str | None = None


def input_text(data: Any | None) -> str:
    if isinstance(data, str):
        return data
    if isinstance(data, dict):
        for key in ("title", "text"):
            if isinstance(data.get(key), str):
                return str(data[key])
    return ""


class CreateIssue(WorkflowReaction[CreateIssueConfig]):
    name = "Create issue"
    description = "Opens an issue on a repository, as the workflow's owner."

    def __init__(self) -> None:
        super().__init__()
        self._config: CreateIssueConfig | None = None

    def set_config(self, config: CreateIssueConfig) -> None:
        self._config = config

    def execute(self, data: Any | None) -> dict[str, Any]:
        if self._config is None:
            raise RuntimeError("github.create_issue runs without a config")
        title, body = self._config.title, self._config.body
        if title is None:
            text = input_text(data).strip()
            if not text:
                raise ValueError("github.create_issue has no title: set 'title' or give a text")
            title = text.splitlines()[0][:MAX_TITLE]
            body = body if body is not None else text
        token = credentials.token("github", "GitHub")
        issue = api.client.create_issue(token, self._config, title, body)
        return {"number": issue.number, "url": issue.html_url}

    @classmethod
    def config_type(cls) -> type[CreateIssueConfig]:
        return CreateIssueConfig

    @classmethod
    def published_keys(cls) -> frozenset[str]:
        return frozenset({"number", "url"})
