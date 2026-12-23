"""OAuth2 service connections, against a fake GitHub token endpoint: no network, no real app."""

import uuid
from collections.abc import AsyncIterator, Callable
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
import jwt
import pytest
from httpx import AsyncClient
from sqlalchemy import text

from src import security
from src.db import session
from src.db.migrate import apply_migrations
from src.oauth import store, tokens

pytestmark = pytest.mark.anyio

Handler = Callable[[dict[str, list[str]]], httpx.Response]


async def new_user(email: str) -> tuple[uuid.UUID, dict[str, str]]:
    async with session.engine.begin() as conn:
        result = await conn.execute(
            text(
                "INSERT INTO users (email, password_hash, confirmed_at) "
                "VALUES (:email, 'unused', now()) RETURNING id"
            ),
            {"email": email},
        )
        user_id: uuid.UUID = result.scalar_one()
    return user_id, {"Authorization": f"Bearer {security.create_access_token(user_id)}"}


async def stored_token(user_id: uuid.UUID) -> str | None:
    async with session.engine.connect() as conn:
        result = await conn.execute(
            text("SELECT access_token FROM subscriptions WHERE user_id = :user"), {"user": user_id}
        )
        row = result.first()
    return None if row is None else str(row[0])


@pytest.fixture(autouse=True)
async def empty_users() -> AsyncIterator[None]:
    async with session.engine.begin() as conn:
        await apply_migrations(conn)
        await conn.execute(text("TRUNCATE users CASCADE"))
    yield
    await session.engine.dispose()


@pytest.fixture
def github(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, list[str]]]:
    """Turns GitHub on with a fake app. Returns the forms its token endpoint received."""
    monkeypatch.setenv("GITHUB_CLIENT_ID", "fake-client-id")
    monkeypatch.setenv("GITHUB_CLIENT_SECRET", "fake-client-secret")
    monkeypatch.setenv("GITHUB_REDIRECT_URI", "http://test/services/github/callback")
    return fake_token_endpoint(
        monkeypatch, lambda form: httpx.Response(200, json={"access_token": "gho_fake"})
    )


def fake_token_endpoint(
    monkeypatch: pytest.MonkeyPatch, handler: Handler
) -> list[dict[str, list[str]]]:
    received: list[dict[str, list[str]]] = []

    def respond(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == "https://github.com/login/oauth/access_token"
        form = parse_qs(request.content.decode())
        received.append(form)
        return handler(form)

    monkeypatch.setattr(
        tokens, "http_client", lambda: httpx.AsyncClient(transport=httpx.MockTransport(respond))
    )
    return received


async def test_connect_needs_a_login_and_a_configured_service(client: AsyncClient) -> None:
    _, alice = await new_user("alice@example.com")

    assert (await client.get("/services/github/connect")).status_code == 401
    # GitHub is off without its client id and secret, like an unknown service.
    assert (await client.get("/services/github/connect", headers=alice)).status_code == 404
    assert (await client.get("/services/gitlab/connect", headers=alice)).status_code == 404


async def test_connect_gives_the_authorization_page(client: AsyncClient, github: list[Any]) -> None:
    alice_id, alice = await new_user("alice@example.com")

    response = await client.get("/services/github/connect", headers=alice)

    url = urlsplit(response.json()["authorize_url"])
    query = {key: values[0] for key, values in parse_qs(url.query).items()}
    assert f"{url.scheme}://{url.netloc}{url.path}" == "https://github.com/login/oauth/authorize"
    assert query["client_id"] == "fake-client-id"
    assert query["redirect_uri"] == "http://test/services/github/callback"
    assert query["scope"] == "public_repo"
    assert security.read_oauth_state(query["state"], "github") == alice_id


async def github_state(client: AsyncClient, user: dict[str, str]) -> dict[str, Any]:
    listed = (await client.get("/services", headers=user)).json()
    found: dict[str, Any] = next(item for item in listed if item["slug"] == "github")
    return found


async def test_callback_stores_the_token_for_the_user_who_started(
    client: AsyncClient, github: list[dict[str, list[str]]]
) -> None:
    alice_id, alice = await new_user("alice@example.com")
    state = security.create_oauth_state(alice_id, "github")

    response = await client.get(
        "/services/github/callback", params={"code": "the-code", "state": state}
    )

    assert response.status_code == 200
    assert await stored_token(alice_id) == "gho_fake"
    assert github[0]["code"] == ["the-code"]
    assert github[0]["client_secret"] == ["fake-client-secret"]
    listed = (await client.get("/services", headers=alice)).json()
    assert listed == [
        {
            "slug": "telegram",
            "name": "Telegram",
            "available": False,  # no bot token on this server
            "connected": False,
            "needs_reconnect": False,
        },
        {
            "slug": "github",
            "name": "GitHub",
            "available": True,
            "connected": True,
            "needs_reconnect": False,
        },
    ]


async def test_a_refused_connection_is_shown_until_the_user_connects_again(
    client: AsyncClient, github: list[Any]
) -> None:
    alice_id, alice = await new_user("alice@example.com")
    callback = {"code": "c", "state": security.create_oauth_state(alice_id, "github")}

    async def state() -> tuple[bool, bool]:
        listed = await github_state(client, alice)
        return listed["connected"], listed["needs_reconnect"]

    assert await state() == (False, False)  # never connected
    await client.get("/services/github/callback", params=callback)
    async with session.SessionLocal() as db:
        assert await store.forget_refused(db, alice_id, "github", "gho_fake")
    assert await state() == (False, True)

    await client.get("/services/github/callback", params=callback)
    assert await state() == (True, False)


async def test_connecting_again_replaces_the_token(
    client: AsyncClient, github: list[Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    alice_id, _ = await new_user("alice@example.com")
    state = security.create_oauth_state(alice_id, "github")
    await client.get("/services/github/callback", params={"code": "one", "state": state})
    fake_token_endpoint(
        monkeypatch, lambda form: httpx.Response(200, json={"access_token": "gho_second"})
    )

    await client.get("/services/github/callback", params={"code": "two", "state": state})

    assert await stored_token(alice_id) == "gho_second"


async def test_callback_refuses_a_state_it_did_not_issue(
    client: AsyncClient, github: list[Any]
) -> None:
    alice_id, _ = await new_user("alice@example.com")
    expired = jwt.encode(
        {
            "sub": str(alice_id),
            "aud": "oauth:github",
            "exp": datetime.now(UTC) - timedelta(minutes=1),
        },
        security.JWT_SECRET,
        algorithm="HS256",
    )
    forged = jwt.encode(
        {"sub": str(alice_id), "aud": "oauth:github", "exp": datetime.now(UTC) + timedelta(1)},
        "not-the-server-secret-but-long-enough-for-hs256",
        algorithm="HS256",
    )
    states = [
        expired,
        forged,
        security.create_oauth_state(alice_id, "discord"),  # issued for another service
        security.create_access_token(alice_id),  # a login token is not a state
    ]

    for state in states:
        response = await client.get(
            "/services/github/callback", params={"code": "the-code", "state": state}
        )
        assert response.status_code == 400, state
    assert (await client.get("/services/github/callback", params={"code": "c"})).status_code == 400
    assert github == []  # the code was never sent to GitHub
    assert await stored_token(alice_id) is None


async def test_a_state_is_not_a_login_token(client: AsyncClient, github: list[Any]) -> None:
    alice_id, _ = await new_user("alice@example.com")
    state = security.create_oauth_state(alice_id, "github")

    response = await client.get("/services", headers={"Authorization": f"Bearer {state}"})

    assert response.status_code == 401


async def test_refused_or_failed_authorizations_store_nothing(
    client: AsyncClient, github: list[Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    alice_id, _ = await new_user("alice@example.com")
    state = security.create_oauth_state(alice_id, "github")

    denied = await client.get(
        "/services/github/callback", params={"error": "access_denied", "state": state}
    )
    fake_token_endpoint(
        monkeypatch, lambda form: httpx.Response(200, json={"error": "bad_verification_code"})
    )
    bad_code = await client.get("/services/github/callback", params={"code": "old", "state": state})

    def down(form: dict[str, list[str]]) -> httpx.Response:
        raise httpx.ConnectError("unreachable")

    fake_token_endpoint(monkeypatch, down)
    unreachable = await client.get(
        "/services/github/callback", params={"code": "c", "state": state}
    )

    assert denied.status_code == 400
    assert bad_code.status_code == 400
    assert "bad_verification_code" in bad_code.json()["detail"]
    assert unreachable.status_code == 502
    assert "fake-client-secret" not in unreachable.text
    assert await stored_token(alice_id) is None


async def test_disconnect_forgets_only_this_users_token(
    client: AsyncClient, github: list[Any]
) -> None:
    alice_id, alice = await new_user("alice@example.com")
    bob_id, bob = await new_user("bob@example.com")
    for user_id in (alice_id, bob_id):
        state = security.create_oauth_state(user_id, "github")
        await client.get("/services/github/callback", params={"code": "c", "state": state})

    assert (await client.delete("/services/github", headers=alice)).status_code == 204
    assert (await client.delete("/services/github", headers=alice)).status_code == 404
    assert await stored_token(alice_id) is None
    assert await stored_token(bob_id) == "gho_fake"
    assert (await github_state(client, bob))["connected"] is True
