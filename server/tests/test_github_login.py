"""Logging in with GitHub, against a fake GitHub (token endpoint and API): no network, no real app."""

import uuid
from collections.abc import AsyncIterator
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from httpx import AsyncClient
from sqlalchemy import text

from src import security
from src.db import session
from src.db.migrate import apply_migrations
from src.oauth import tokens

pytestmark = pytest.mark.anyio

EMAILS = [
    {"email": "old@example.com", "primary": False, "verified": True},
    {"email": "ada@example.com", "primary": True, "verified": True},
]


@pytest.fixture(autouse=True)
async def empty_users() -> AsyncIterator[None]:
    async with session.engine.begin() as conn:
        await apply_migrations(conn)
        await conn.execute(text("TRUNCATE users CASCADE"))
    yield
    await session.engine.dispose()


@pytest.fixture
def github(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """A fake GitHub app and account. Change the account's id or emails to test other accounts."""
    monkeypatch.setenv("GITHUB_CLIENT_ID", "fake-client-id")
    monkeypatch.setenv("GITHUB_CLIENT_SECRET", "fake-client-secret")
    monkeypatch.setenv("GITHUB_REDIRECT_URI", "http://test/services/github/callback")
    monkeypatch.setenv("FRONTEND_URL", "http://web.test")
    account: dict[str, Any] = {"id": 4242, "emails": EMAILS}

    def respond(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url == "https://github.com/login/oauth/access_token":
            return httpx.Response(200, json={"access_token": "gho_login"})
        assert request.headers["Authorization"] == "Bearer gho_login"
        if url == "https://api.github.com/user":
            return httpx.Response(200, json={"id": account["id"], "login": "ada"})
        if url == "https://api.github.com/user/emails":
            return httpx.Response(200, json=account["emails"])
        return httpx.Response(404)

    monkeypatch.setattr(
        tokens, "http_client", lambda: httpx.AsyncClient(transport=httpx.MockTransport(respond))
    )
    return account


async def log_in(client: AsyncClient) -> dict[str, str]:
    """Starts a login, comes back from GitHub, and returns what the web client receives."""
    start = await client.get("/auth/github")
    assert start.status_code == 200
    query = parse_qs(urlsplit(start.json()["authorize_url"]).query)
    assert "user:email" in query["scope"][0]
    back = await client.get(
        "/services/github/callback", params={"code": "abc", "state": query["state"][0]}
    )
    assert back.status_code == 303
    location = urlsplit(back.headers["location"])
    assert f"{location.scheme}://{location.netloc}{location.path}" == "http://web.test/login"
    return {key: values[0] for key, values in parse_qs(location.fragment).items()}


async def user_of(token: str) -> tuple[str, bool]:
    user_id = security.read_access_token(token)
    assert user_id is not None
    async with session.engine.connect() as conn:
        row = (
            await conn.execute(
                text("SELECT email, confirmed_at IS NOT NULL FROM users WHERE id = :id"),
                {"id": user_id},
            )
        ).one()
    return row[0], row[1]


async def test_a_new_github_account_opens_a_confirmed_account(
    client: AsyncClient, github: dict[str, Any]
) -> None:
    first = await log_in(client)
    assert await user_of(first["token"]) == ("ada@example.com", True)

    # The same GitHub account opens the same AREA account. The login token is not kept as the
    # GitHub service connection: login and services stay apart.
    again = await log_in(client)
    assert security.read_access_token(again["token"]) == security.read_access_token(first["token"])
    services = await client.get("/services", headers={"Authorization": f"Bearer {again['token']}"})
    github_service = next(item for item in services.json() if item["slug"] == "github")
    assert (github_service["connected"], github_service["needs_reconnect"]) == (False, False)

    # It has no password of its own: the password login stays closed.
    login = await client.post("/auth/login", json={"email": "ada@example.com", "password": ""})
    assert login.status_code in (401, 422)


async def test_an_account_is_never_linked_by_email_alone(
    client: AsyncClient, github: dict[str, Any]
) -> None:
    async with session.engine.begin() as conn:
        await conn.execute(
            text("INSERT INTO users (email, password_hash) VALUES ('Ada@Example.com', 'unused')")
        )

    assert await log_in(client) == {"error": "email_taken"}
    async with session.engine.connect() as conn:
        linked = await conn.execute(text("SELECT count(*) FROM user_identities"))
        confirmed = await conn.execute(text("SELECT confirmed_at FROM users"))
    assert linked.scalar_one() == 0
    assert confirmed.scalar_one() is None


async def test_an_account_without_a_verified_email_is_refused(
    client: AsyncClient, github: dict[str, Any]
) -> None:
    github["emails"] = [{"email": "ada@example.com", "primary": True, "verified": False}]
    assert await log_in(client) == {"error": "no_email"}


async def test_a_refused_authorization_goes_back_with_an_error(
    client: AsyncClient, github: dict[str, Any]
) -> None:
    start = await client.get("/auth/github")
    state = parse_qs(urlsplit(start.json()["authorize_url"]).query)["state"][0]
    back = await client.get(
        "/services/github/callback", params={"error": "access_denied", "state": state}
    )
    assert back.status_code == 303
    assert back.headers["location"] == "http://web.test/login#error=refused"


async def test_a_login_state_is_not_a_connection_state(client: AsyncClient) -> None:
    login_state = security.create_login_state("github")
    assert security.read_oauth_state(login_state, "github") is None
    assert not security.is_login_state(
        security.create_oauth_state(uuid.uuid4(), "github"), "github"
    )
    assert security.read_access_token(login_state) is None


async def test_login_with_github_needs_the_app_configured(client: AsyncClient) -> None:
    assert (await client.get("/auth/github")).status_code == 404
