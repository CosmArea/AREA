"""Small client for the GitHub REST API, called with the token of the workflow's owner.

Errors name the repository and GitHub's answer, never the token.
"""

import logging
from typing import Any

import httpx
from pydantic import BaseModel, Field, TypeAdapter, ValidationError

from src.oauth import credentials

API_URL = "https://api.github.com"
TIMEOUT_SECONDS = 10
# GitHub refuses requests without a User-Agent. A generic name: no personal data in it.
USER_AGENT = "AREA-server"

logging.getLogger("httpx").setLevel(logging.WARNING)

# GitHub's own rules for names: they also keep a config from reaching another API path.
OWNER_PATTERN = r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$"
REPO_PATTERN = r"^[A-Za-z0-9._-]{1,100}$"


class GitHubError(Exception):
    """A GitHub call failed. The message never holds the token."""


class GitHubTokenError(GitHubError, credentials.TokenRefusedError):
    """GitHub refused the token: the user revoked AREA, or the token was deleted."""


class Repository(BaseModel):
    """The repository a node works on, shared by the configs of the service."""

    owner: str = Field(pattern=OWNER_PATTERN)
    repo: str = Field(pattern=REPO_PATTERN)

    @property
    def full_name(self) -> str:
        return f"{self.owner}/{self.repo}"


class User(BaseModel):
    login: str


class Label(BaseModel):
    name: str


class Issue(BaseModel):
    number: int
    title: str
    html_url: str
    body: str | None = None
    user: User
    labels: list[Label] = []
    pull_request: dict[str, Any] | None = None


ISSUE = TypeAdapter(Issue)
ISSUES = TypeAdapter(list[Issue])


class GitHubClient:
    def __init__(self, http: httpx.Client | None = None) -> None:
        self._http = http if http is not None else httpx.Client(timeout=TIMEOUT_SECONDS)

    def recent_issues(
        self, token: str, repository: Repository, etag: str | None = None
    ) -> tuple[list[Issue] | None, str | None]:
        """
        The 20 newest issues and pull requests, newest first, with the ETag of the answer.
        None when nothing changed since `etag` (a 304 does not count in the rate limit).
        """
        response = self._send(
            "GET",
            f"/repos/{repository.full_name}/issues",
            token,
            repository,
            params={"state": "all", "sort": "created", "direction": "desc", "per_page": 20},
            headers={"If-None-Match": etag} if etag else {},
        )
        if response.status_code == 304:
            return None, etag
        return self._read(ISSUES, response), response.headers.get("ETag")

    def create_issue(
        self, token: str, repository: Repository, title: str, body: str | None
    ) -> Issue:
        payload: dict[str, Any] = {"title": title}
        if body is not None:
            payload["body"] = body
        response = self._send(
            "POST", f"/repos/{repository.full_name}/issues", token, repository, json=payload
        )
        return self._read(ISSUE, response)

    def _send(
        self,
        method: str,
        path: str,
        token: str,
        repository: Repository,
        **kwargs: Any,
    ) -> httpx.Response:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": USER_AGENT,
            "Authorization": f"Bearer {token}",
            **kwargs.pop("headers", {}),
        }
        try:
            response = self._http.request(method, API_URL + path, headers=headers, **kwargs)
        except httpx.HTTPError as err:
            raise GitHubError(f"GitHub did not answer: {type(err).__name__}") from None

        status = response.status_code
        if status < 400:
            return response
        if status == 401:
            raise GitHubTokenError("github", "GitHub refused the token: connect GitHub again")
        if status in (403, 429) and response.headers.get("x-ratelimit-remaining") == "0":
            raise GitHubError("GitHub rate limit reached, retrying later")
        if status == 403:
            raise GitHubError(f"GitHub refused access to {repository.full_name}")
        if status == 404:
            raise GitHubError(
                f"repository {repository.full_name} not found, or not visible to the connected account"
            )
        if status == 410:
            raise GitHubError(f"issues are turned off on {repository.full_name}")
        raise GitHubError(f"GitHub answered {status} for {repository.full_name}")

    @staticmethod
    def _read[T](adapter: TypeAdapter[T], response: httpx.Response) -> T:
        try:
            return adapter.validate_python(response.json())
        except ValidationError, ValueError:
            raise GitHubError("GitHub sent an unexpected answer") from None


client = GitHubClient()
