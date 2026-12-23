import httpx
import pytest
from pydantic import ValidationError

from src.oauth import credentials
from src.services.github import client as api

from .conftest import TOKEN, FakeGitHub, issue

REPO = api.Repository(owner="team", repo="area")


def test_reads_the_newest_issues_with_the_owner_token(github: FakeGitHub) -> None:
    github.issues = [issue(1), issue(2)]

    issues, etag = api.client.recent_issues(TOKEN, REPO)

    assert [item.number for item in issues or []] == [2, 1]
    request = github.requests[0]
    assert request.url.path == "/repos/team/area/issues"
    assert request.url.params["sort"] == "created"
    assert request.headers["Authorization"] == f"Bearer {TOKEN}"
    assert request.headers["User-Agent"] == "AREA-server"
    # Nothing changed: GitHub answers 304, which does not count in the rate limit.
    assert api.client.recent_issues(TOKEN, REPO, etag) == (None, etag)


@pytest.mark.parametrize(
    ("answer", "message"),
    [
        (httpx.Response(401), "connect GitHub again"),
        (httpx.Response(403, headers={"x-ratelimit-remaining": "0"}), "rate limit"),
        (httpx.Response(403), "refused access to team/area"),
        (httpx.Response(404), "team/area not found"),
        (httpx.Response(500), "answered 500"),
        (httpx.Response(200, json={"not": "a list"}), "unexpected answer"),
        (httpx.ConnectError("down"), "did not answer"),
    ],
)
def test_errors_name_the_repository_never_the_token(
    github: FakeGitHub, answer: httpx.Response | httpx.HTTPError, message: str
) -> None:
    github.failure = answer

    with pytest.raises(api.GitHubError, match=message) as error:
        api.client.recent_issues(TOKEN, REPO)
    assert TOKEN not in str(error.value)


def test_only_a_401_means_the_token_was_refused(github: FakeGitHub) -> None:
    """The runner then asks the owner to connect again: a 403 or a 404 must not do that."""
    github.failure = httpx.Response(401)
    with pytest.raises(credentials.TokenRefusedError) as refused:
        api.client.recent_issues(TOKEN, REPO)
    assert refused.value.service == "github"

    for status in (403, 404, 500):
        github.failure = httpx.Response(status)
        with pytest.raises(api.GitHubError) as error:
            api.client.recent_issues(TOKEN, REPO)
        assert not isinstance(error.value, credentials.TokenRefusedError)


@pytest.mark.parametrize(
    ("owner", "repo"), [("team/../orgs", "area"), ("team", "area/../../user"), ("", "area")]
)
def test_names_cannot_reach_another_api_path(owner: str, repo: str) -> None:
    with pytest.raises(ValidationError):
        api.Repository(owner=owner, repo=repo)
