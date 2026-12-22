"""Tokens are refreshed before they expire, against a fake provider: no network, no real app."""

import asyncio
import logging
import uuid
from collections.abc import AsyncIterator, Callable
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import parse_qs

import httpx
import pytest
from sqlalchemy import Row, text

from src.db import session
from src.db.migrate import apply_migrations
from src.oauth import providers, refresh, tokens

pytestmark = pytest.mark.anyio

SOON = timedelta(minutes=2)
LATER = timedelta(hours=1)
EXPIRED = timedelta(minutes=-1)

FAKE = providers.Provider(
    slug="fake",
    name="Fake",
    authorize_url="https://fake.test/authorize",
    token_url="https://fake.test/token",  # noqa: S106 (a URL)
    scopes="",
    client_id="fake-client-id",
    client_secret="fake-client-secret",  # noqa: S106 (a test value)
    redirect_uri="http://test/services/fake/callback",
)

type Form = dict[str, list[str]]


class FakeProvider:
    """Answers like a token endpoint, and keeps the forms it received."""

    def __init__(self) -> None:
        self.received: list[Form] = []
        self.delay = 0.0
        self.answer: Callable[[], httpx.Response] = lambda: httpx.Response(
            200, json={"access_token": "new-access", "expires_in": 3600}
        )

    async def respond(self, request: httpx.Request) -> httpx.Response:
        assert str(request.url) == FAKE.token_url
        self.received.append(parse_qs(request.content.decode()))
        await asyncio.sleep(self.delay)
        return self.answer()


@pytest.fixture(autouse=True)
async def empty_db() -> AsyncIterator[None]:
    async with session.engine.begin() as conn:
        await apply_migrations(conn)
        await conn.execute(text("TRUNCATE users CASCADE"))
        await conn.execute(
            text("INSERT INTO services (slug, name) VALUES ('fake', 'Fake') ON CONFLICT DO NOTHING")
        )
    yield
    async with session.engine.begin() as conn:
        await conn.execute(text("DELETE FROM services WHERE slug = 'fake'"))
    await session.engine.dispose()


@pytest.fixture
def provider(monkeypatch: pytest.MonkeyPatch) -> FakeProvider:
    fake = FakeProvider()
    monkeypatch.setitem(providers.KNOWN, "fake", lambda: FAKE)
    monkeypatch.setattr(
        tokens,
        "http_client",
        lambda: httpx.AsyncClient(transport=httpx.MockTransport(fake.respond)),
    )
    return fake


async def connect(expires_in: timedelta | None, renewed_with: str | None = "old-refresh") -> Any:
    """A user connected to the fake service. Returns the id of the connection."""
    async with session.engine.begin() as conn:
        result = await conn.execute(
            text(
                "WITH u AS (INSERT INTO users (email, password_hash) "
                "VALUES (:email, 'unused') RETURNING id) "
                "INSERT INTO subscriptions "
                "(user_id, service_id, access_token, refresh_token, expires_at) "
                "SELECT u.id, s.id, 'old-access', :refresh, :expires FROM u, services s "
                "WHERE s.slug = 'fake' RETURNING id"
            ),
            {
                "email": f"{uuid.uuid4()}@example.com",
                "refresh": renewed_with,
                "expires": datetime.now(UTC) + expires_in if expires_in is not None else None,
            },
        )
        return result.scalar_one()


async def stored(connection: Any) -> Row[Any]:
    async with session.engine.connect() as conn:
        result = await conn.execute(
            text(
                "SELECT access_token AS access, refresh_token AS refresh, expires_at AS expires "
                "FROM subscriptions WHERE id = :id"
            ),
            {"id": connection},
        )
        return result.one()


async def test_a_token_about_to_expire_is_refreshed(provider: FakeProvider) -> None:
    connection = await connect(SOON)

    await refresh.refresh_due()

    row = await stored(connection)
    assert row.access == "new-access"
    assert row.refresh == "old-refresh"  # the provider gave no new one: it stays valid
    assert row.expires > datetime.now(UTC) + timedelta(minutes=55)
    assert provider.received == [
        {
            "grant_type": ["refresh_token"],
            "refresh_token": ["old-refresh"],
            "client_id": ["fake-client-id"],
            "client_secret": ["fake-client-secret"],
        }
    ]


async def test_a_new_refresh_token_replaces_the_old_one(provider: FakeProvider) -> None:
    provider.answer = lambda: httpx.Response(
        200,
        json={"access_token": "new-access", "refresh_token": "new-refresh", "expires_in": 3600},
    )
    connection = await connect(SOON)

    await refresh.refresh_due()

    assert (await stored(connection)).refresh == "new-refresh"


async def test_an_expired_token_is_still_refreshed(provider: FakeProvider) -> None:
    """The server was stopped for longer than the token's life."""
    connection = await connect(EXPIRED)

    await refresh.refresh_due()

    assert (await stored(connection)).access == "new-access"


@pytest.mark.parametrize("expires_in", [LATER, None])
async def test_a_token_that_does_not_expire_soon_is_left_alone(
    provider: FakeProvider, expires_in: timedelta | None
) -> None:
    connection = await connect(expires_in)

    await refresh.refresh_due()

    assert (await stored(connection)).access == "old-access"
    assert provider.received == []


async def test_a_revoked_access_has_to_be_connected_again(provider: FakeProvider) -> None:
    provider.answer = lambda: httpx.Response(400, json={"error": "invalid_grant"})
    connection = await connect(SOON)

    await refresh.refresh_due()
    await refresh.refresh_due()

    assert tuple(await stored(connection)) == (None, None, None)
    assert len(provider.received) == 1  # not tried again


def unreachable() -> httpx.Response:
    raise httpx.ConnectError("unreachable")


@pytest.mark.parametrize(
    "answer",
    [
        unreachable,
        lambda: httpx.Response(503, text="down"),
        # Our own settings are wrong: the user's access is still good.
        lambda: httpx.Response(401, json={"error": "invalid_client"}),
    ],
)
async def test_any_other_failure_keeps_the_tokens_and_tries_again(
    provider: FakeProvider, answer: Callable[[], httpx.Response]
) -> None:
    works = provider.answer
    provider.answer = answer
    connection = await connect(EXPIRED)

    await refresh.refresh_due()
    row = await stored(connection)
    assert (row.access, row.refresh) == ("old-access", "old-refresh")

    provider.answer = works
    await refresh.refresh_due()
    assert (await stored(connection)).access == "new-access"


async def test_a_service_turned_off_on_this_server_keeps_its_tokens(
    provider: FakeProvider, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(providers.KNOWN, "fake", lambda: None)
    connection = await connect(EXPIRED)

    await refresh.refresh_due()

    assert (await stored(connection)).access == "old-access"


async def test_without_a_refresh_token_the_access_lasts_until_it_expires(
    provider: FakeProvider,
) -> None:
    working = await connect(SOON, renewed_with=None)
    over = await connect(EXPIRED, renewed_with=None)

    await refresh.refresh_due()

    assert (await stored(working)).access == "old-access"
    assert (await stored(over)).access is None
    assert provider.received == []


async def test_two_servers_never_send_the_same_refresh_token(provider: FakeProvider) -> None:
    provider.delay = 0.2
    connection = await connect(SOON)

    await asyncio.gather(refresh.refresh_due(), refresh.refresh_due())

    assert len(provider.received) == 1
    assert (await stored(connection)).access == "new-access"


async def test_one_failure_does_not_stop_the_others(provider: FakeProvider) -> None:
    answers = [httpx.Response(200, json=["unexpected"]), provider.answer()]
    provider.answer = lambda: answers.pop(0)
    first = await connect(EXPIRED)
    second = await connect(SOON)

    await refresh.refresh_due()

    assert (await stored(first)).access == "old-access"
    assert (await stored(second)).access == "new-access"


async def test_no_token_or_secret_is_logged(
    provider: FakeProvider, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    await connect(SOON)
    await refresh.refresh_due()
    for code in ("invalid_grant", "invalid_client"):
        provider.answer = lambda code=code: httpx.Response(400, json={"error": code})  # type: ignore[misc]
        await connect(SOON)
        await refresh.refresh_due()

    assert "invalid_grant" in caplog.text
    for secret in ("old-access", "old-refresh", "new-access", "fake-client-secret"):
        assert secret not in caplog.text


async def test_the_loop_survives_a_failed_pass(monkeypatch: pytest.MonkeyPatch) -> None:
    passes = 0
    twice = asyncio.Event()

    async def failing() -> None:
        nonlocal passes
        passes += 1
        if passes == 2:
            twice.set()
        raise RuntimeError("database down")

    monkeypatch.setattr(refresh, "refresh_due", failing)
    monkeypatch.setattr(refresh, "CHECK_SECONDS", 0)
    loop = asyncio.create_task(refresh.forever())
    try:
        await asyncio.wait_for(twice.wait(), timeout=5)
    finally:
        loop.cancel()
