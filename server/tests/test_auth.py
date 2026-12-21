import asyncio
from collections.abc import AsyncIterator

import jwt
import pytest
from httpx import AsyncClient
from sqlalchemy import text

from src import security
from src.db import session
from src.db.migrate import apply_migrations

pytestmark = pytest.mark.anyio

EMAIL = "alice@example.com"
PASSWORD = "correct-horse-battery"  # noqa: S105 (test data)


@pytest.fixture(autouse=True)
def require_confirmation(monkeypatch: pytest.MonkeyPatch) -> None:
    """These tests cover the confirmation step, which is off by default."""
    monkeypatch.setenv("REQUIRE_EMAIL_CONFIRMATION", "true")


@pytest.fixture(autouse=True)
async def empty_users() -> AsyncIterator[None]:
    """Applies the migrations, then starts each test with no user."""
    async with session.engine.begin() as conn:
        await apply_migrations(conn)
        await conn.execute(text("TRUNCATE users CASCADE"))
    yield
    # Each test runs in its own event loop: do not keep its connections in the pool.
    await session.engine.dispose()


async def register(
    client: AsyncClient, caplog: pytest.LogCaptureFixture, email: str = EMAIL
) -> str:
    """Registers an account and returns the confirmation token written to the logs."""
    caplog.clear()
    with caplog.at_level("WARNING", logger="src.api.routes.auth"):
        response = await client.post("/auth/register", json={"email": email, "password": PASSWORD})
    assert response.status_code == 201
    args = caplog.records[-1].args
    assert isinstance(args, tuple)
    return str(args[1])


async def test_register_then_same_email_is_refused(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    await register(client, caplog)

    response = await client.post(
        "/auth/register", json={"email": EMAIL.upper(), "password": PASSWORD}
    )

    assert response.status_code == 409


async def test_register_same_email_at_the_same_time(client: AsyncClient) -> None:
    body = {"email": EMAIL, "password": PASSWORD}

    responses = await asyncio.gather(
        client.post("/auth/register", json=body), client.post("/auth/register", json=body)
    )

    assert sorted(r.status_code for r in responses) == [201, 409]


async def test_register_rejects_invalid_input(client: AsyncClient) -> None:
    bad_email = await client.post("/auth/register", json={"email": "nope", "password": PASSWORD})
    short_password = await client.post("/auth/register", json={"email": EMAIL, "password": "short"})

    assert bad_email.status_code == 422
    assert short_password.status_code == 422


async def test_confirm_works_once(client: AsyncClient, caplog: pytest.LogCaptureFixture) -> None:
    token = await register(client, caplog)

    first = await client.post("/auth/confirm", json={"token": token})
    second = await client.post("/auth/confirm", json={"token": token})

    assert first.status_code == 200
    assert second.status_code == 400


async def test_confirm_unknown_token(client: AsyncClient) -> None:
    response = await client.post("/auth/confirm", json={"token": "unknown"})

    assert response.status_code == 400


async def test_login_unknown_email(client: AsyncClient) -> None:
    response = await client.post("/auth/login", json={"email": EMAIL, "password": PASSWORD})

    assert response.status_code == 401


async def test_login_wrong_password(client: AsyncClient, caplog: pytest.LogCaptureFixture) -> None:
    token = await register(client, caplog)
    await client.post("/auth/confirm", json={"token": token})

    response = await client.post("/auth/login", json={"email": EMAIL, "password": "wrong-password"})

    assert response.status_code == 401


async def test_login_before_confirming(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    await register(client, caplog)

    response = await client.post("/auth/login", json={"email": EMAIL, "password": PASSWORD})

    assert response.status_code == 403


async def test_login_after_confirming(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    token = await register(client, caplog)
    await client.post("/auth/confirm", json={"token": token})

    response = await client.post("/auth/login", json={"email": EMAIL, "password": PASSWORD})

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"  # noqa: S105 (not a password)
    claims = jwt.decode(body["access_token"], security.JWT_SECRET, algorithms=["HS256"])
    async with session.engine.connect() as conn:
        user_id = await conn.scalar(text("SELECT id FROM users WHERE email = :e"), {"e": EMAIL})
    assert claims["sub"] == str(user_id)


async def test_login_checks_a_password_even_for_an_unknown_email(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []
    check_password = security.check_password

    def spy(password_hash: str, password: str) -> bool:
        calls.append(password_hash)
        return check_password(password_hash, password)

    monkeypatch.setattr(security, "check_password", spy)

    response = await client.post("/auth/login", json={"email": EMAIL, "password": PASSWORD})

    assert response.status_code == 401
    assert len(calls) == 1


async def test_without_confirmation_a_new_account_logs_in_at_once(
    client: AsyncClient, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("REQUIRE_EMAIL_CONFIRMATION")
    with caplog.at_level("WARNING", logger="src.api.routes.auth"):
        response = await client.post("/auth/register", json={"email": EMAIL, "password": PASSWORD})
    assert response.status_code == 201
    assert not caplog.records  # no confirmation token to log

    login = await client.post("/auth/login", json={"email": EMAIL, "password": PASSWORD})
    assert login.status_code == 200
