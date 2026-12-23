"""Linking a Telegram chat, from the API to the workflows, against a fake Bot API."""

import asyncio
import uuid
from collections.abc import AsyncIterator
from typing import Any
from urllib.parse import parse_qs, urlsplit

import pytest
from httpx import AsyncClient
from sqlalchemy import bindparam, text
from sqlalchemy.dialects.postgresql import JSONB

from src import security
from src.api.routes import connections
from src.db import session
from src.db.migrate import apply_migrations
from src.runner import Runner
from src.services.telegram import reaction
from src.services.telegram.broker import broker
from src.services.telegram.client import TelegramClient
from src.services.telegram.link import disconnect_chat, masked, use_link
from tests.services.telegram.fake_api import FakeBotApi, error, message, ok

pytestmark = pytest.mark.anyio

ALICE_CHAT, BOB_CHAT = 7, 8


class Bot:
    """The fake Telegram: names the bot, and accepts messages unless the user blocked it."""

    def __init__(self) -> None:
        self.down = False
        self.blocked = False
        self.api = FakeBotApi(self._answer)

    def _answer(self, method: str, params: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        if self.down:
            return error(500, "down")
        if method == "getMe":
            return ok({"id": 1, "username": "AreaBot"})
        if self.blocked:
            return error(403, "Forbidden: bot was blocked by the user")
        return ok({"message_id": 1})

    def sent(self) -> list[tuple[int, str]]:
        return [(p["chat_id"], p["text"]) for method, p in self.api.calls if method != "getMe"]


@pytest.fixture(autouse=True)
async def empty_users() -> AsyncIterator[None]:
    async with session.engine.begin() as conn:
        await apply_migrations(conn)
        await conn.execute(text("TRUNCATE users CASCADE"))
    yield
    await session.engine.dispose()


@pytest.fixture
def bot(monkeypatch: pytest.MonkeyPatch) -> Bot:
    bot = Bot()
    client: TelegramClient = bot.api.client()
    monkeypatch.setattr(connections, "shared_client", lambda: client)
    monkeypatch.setattr(reaction, "shared_client", lambda: client)
    return bot


async def new_user() -> tuple[uuid.UUID, dict[str, str]]:
    async with session.engine.begin() as conn:
        result = await conn.execute(
            text(
                "INSERT INTO users (email, password_hash, confirmed_at) "
                "VALUES (:email, 'unused', now()) RETURNING id"
            ),
            {"email": f"{uuid.uuid4()}@example.com"},
        )
        user: uuid.UUID = result.scalar_one()
    return user, {"Authorization": f"Bearer {security.create_access_token(user)}"}


async def link_of(client: AsyncClient, user: dict[str, str]) -> str:
    """The token of a new link, as the user's phone sends it to the bot."""
    response = await client.get("/services/telegram/connect", headers=user)
    assert response.status_code == 200
    url = urlsplit(str(response.json()["authorize_url"]))
    assert f"{url.scheme}://{url.netloc}{url.path}" == "https://t.me/AreaBot"
    token: str = parse_qs(url.query)["start"][0]
    assert len(token) <= 64  # Telegram's limit
    return token


async def state(client: AsyncClient, user: dict[str, str]) -> dict[str, Any]:
    listed = (await client.get("/services", headers=user)).json()
    found: dict[str, Any] = next(item for item in listed if item["slug"] == "telegram")
    return {key: found[key] for key in ("available", "connected", "needs_reconnect")}


async def chats() -> dict[uuid.UUID, str]:
    async with session.engine.connect() as conn:
        result = await conn.execute(text("SELECT user_id, access_token FROM subscriptions"))
        return {user: chat for user, chat in result}


async def save_echo(user: uuid.UUID, config: dict[str, Any] | None = None) -> None:
    """A workflow that answers each message with its own text."""
    definition = {
        "workflow": {},
        "nodes": [
            {
                "id": "start",
                "type": "control",
                "control": "start",
                "event-type": "telegram.message_received",
                "config": config or {},
                "next": "send",
            },
            {
                "id": "send",
                "type": "reaction",
                "reaction-type": "telegram.send_message",
                "config": config or {},
                "next": "end",
            },
            {"id": "end", "type": "control", "control": "end"},
        ],
    }
    async with session.engine.begin() as conn:
        await conn.execute(
            text(
                "INSERT INTO workflows (user_id, name, definition) VALUES (:user, 'echo', :def)"
            ).bindparams(bindparam("def", type_=JSONB)),
            {"user": user, "def": definition},
        )


async def test_a_user_links_and_unlinks_a_chat(client: AsyncClient, bot: Bot) -> None:
    alice_id, alice = await new_user()
    nothing = {"available": True, "connected": False, "needs_reconnect": False}
    assert await state(client, alice) == nothing

    assert await use_link(await link_of(client, alice), ALICE_CHAT)
    assert await chats() == {alice_id: "7"}
    assert await state(client, alice) == nothing | {"connected": True}

    assert (await client.delete("/services/telegram", headers=alice)).status_code == 204
    assert await chats() == {}
    assert await state(client, alice) == nothing
    assert (await client.delete("/services/telegram", headers=alice)).status_code == 404


async def test_disconnecting_cancels_the_link_not_opened_yet(client: AsyncClient, bot: Bot) -> None:
    _, alice = await new_user()
    await use_link(await link_of(client, alice), ALICE_CHAT)
    pending = await link_of(client, alice)
    assert (await client.delete("/services/telegram", headers=alice)).status_code == 204
    assert await use_link(pending, ALICE_CHAT) is None

    never_opened = await link_of(client, alice)  # no chat to disconnect, but the link goes too
    assert (await client.delete("/services/telegram", headers=alice)).status_code == 404
    assert await use_link(never_opened, ALICE_CHAT) is None
    assert await chats() == {}


async def test_a_chat_leaves_every_account_but_no_other_chat_does(
    client: AsyncClient, bot: Bot
) -> None:
    users = [await new_user() for _ in range(3)]
    for (_, user), chat in zip(users, (ALICE_CHAT, ALICE_CHAT, BOB_CHAT), strict=True):
        await use_link(await link_of(client, user), chat)

    await disconnect_chat(ALICE_CHAT)

    assert await chats() == {users[2][0]: "8"}


async def test_the_linked_account_is_named_without_giving_its_address(
    client: AsyncClient, bot: Bot
) -> None:
    _, alice = await new_user()
    account = await use_link(await link_of(client, alice), ALICE_CHAT)
    assert account is not None
    assert len(account) == len("x***@example.com")
    assert account.endswith("***@example.com")
    assert masked("mallory@example.com") == "m***@example.com"


async def test_a_link_works_once_even_used_twice_at_once(client: AsyncClient, bot: Bot) -> None:
    alice_id, alice = await new_user()
    token = await link_of(client, alice)

    used = await asyncio.gather(use_link(token, ALICE_CHAT), use_link(token, BOB_CHAT))

    assert sorted(account is not None for account in used) == [False, True]
    assert len(await chats()) == 1
    assert not await use_link(token, BOB_CHAT)


async def test_unknown_expired_and_replaced_links_are_refused(
    client: AsyncClient, bot: Bot
) -> None:
    _, alice = await new_user()
    assert not await use_link("unknown", ALICE_CHAT)

    replaced = await link_of(client, alice)
    expired = await link_of(client, alice)
    assert not await use_link(replaced, ALICE_CHAT)
    async with session.engine.begin() as conn:
        await conn.execute(text("UPDATE telegram_link_tokens SET expires_at = now()"))
    assert not await use_link(expired, ALICE_CHAT)
    assert await chats() == {}


async def test_the_token_is_not_stored_and_lasts_10_minutes(client: AsyncClient, bot: Bot) -> None:
    _, alice = await new_user()
    token = await link_of(client, alice)

    async with session.engine.connect() as conn:
        row = (
            await conn.execute(
                text(
                    "SELECT token_hash, extract(epoch FROM expires_at - now()) AS seconds "
                    "FROM telegram_link_tokens"
                )
            )
        ).one()
    assert token not in row.token_hash
    assert 590 < row.seconds <= 600


async def test_two_accounts_can_link_the_same_chat(client: AsyncClient, bot: Bot) -> None:
    for _ in range(2):
        _, user = await new_user()
        assert await use_link(await link_of(client, user), ALICE_CHAT)
    assert list((await chats()).values()) == ["7", "7"]


async def test_no_link_without_a_bot_or_when_telegram_is_down(
    client: AsyncClient, bot: Bot, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, alice = await new_user()
    bot.down = True
    assert (await client.get("/services/telegram/connect", headers=alice)).status_code == 502
    assert (await client.get("/services/telegram/connect")).status_code == 401

    monkeypatch.setattr(connections, "shared_client", lambda: None)
    assert (await client.get("/services/telegram/connect", headers=alice)).status_code == 404
    assert (await state(client, alice))["available"] is False


async def test_workflows_only_see_the_chat_of_their_owner(client: AsyncClient, bot: Bot) -> None:
    alice_id, alice = await new_user()
    bob_id, bob = await new_user()
    await use_link(await link_of(client, alice), ALICE_CHAT)
    await use_link(await link_of(client, bob), BOB_CHAT)
    # Saved before chats were linked: Alice named Bob's chat in her workflow.
    await save_echo(alice_id, {"chat_id": BOB_CHAT})
    runner = Runner(tick_seconds=0, run_timeout_seconds=5)
    await runner.sync()  # as at startup: listening before any poll

    broker.publish(message(1, BOB_CHAT, "for bob")["message"])
    broker.publish(message(2, ALICE_CHAT, "for alice")["message"])
    await runner.tick()
    await runner.drain()

    assert bot.sent() == [(ALICE_CHAT, "for alice")]


async def test_a_blocked_bot_has_to_be_connected_again(client: AsyncClient, bot: Bot) -> None:
    alice_id, alice = await new_user()
    await use_link(await link_of(client, alice), ALICE_CHAT)
    await save_echo(alice_id)
    runner = Runner(tick_seconds=0, run_timeout_seconds=5)
    await runner.sync()

    bot.blocked = True
    broker.publish(message(1, ALICE_CHAT, "hello")["message"])
    await runner.tick()
    await runner.drain()

    assert (await state(client, alice))["needs_reconnect"] is True
    assert len(bot.sent()) == 1  # not retried
    assert broker.publish(message(2, ALICE_CHAT, "again")["message"]) is True
    await runner.tick()  # the runner sees the change without a restart
    assert broker.publish(message(3, ALICE_CHAT, "again")["message"]) is False

    bot.blocked = False
    await use_link(await link_of(client, alice), ALICE_CHAT)
    await runner.tick()
    broker.publish(message(4, ALICE_CHAT, "back")["message"])
    await runner.tick()
    await runner.drain()
    assert bot.sent()[-1] == (ALICE_CHAT, "back")
    assert (await state(client, alice))["connected"] is True
