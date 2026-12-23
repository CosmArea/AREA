"""Links a private Telegram chat to an AREA account, with a link the user opens in Telegram.

The link carries a random token (https://t.me/<bot>?start=<token>). Telegram sends it back to the
bot as "/start <token>" from the user's chat, which proves both who the user is and that the chat
is theirs: nobody ever types a chat id.

It does not prove that whoever opens it owns the account: someone can send their own link to a
victim. So the bot names the account it linked, and "/disconnect" undoes it from the chat.

The token is found by its SHA-256 hash, so how long the search takes tells nothing about it.
"""

import asyncio
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src import security
from src.db.session import SessionLocal
from src.oauth import store
from src.oauth.tokens import TokenSet
from src.services.telegram.client import TelegramClient

SLUG = "telegram"
LIFETIME = timedelta(minutes=10)


async def new_link(session: AsyncSession, user: uuid.UUID, client: TelegramClient) -> str:
    """The link that connects the chat of whoever opens it to this user. Works once."""
    username = await asyncio.to_thread(client.username)
    token = security.new_confirmation_token()
    await session.execute(
        text(
            "INSERT INTO telegram_link_tokens (user_id, token_hash, expires_at) "
            "VALUES (:user, :hash, :expires) ON CONFLICT (user_id) DO UPDATE "
            "SET token_hash = EXCLUDED.token_hash, expires_at = EXCLUDED.expires_at"
        ),
        {
            "user": user,
            "hash": security.hash_token(token),
            "expires": datetime.now(UTC) + LIFETIME,
        },
    )
    await session.commit()
    return f"https://t.me/{username}?start={token}"


def masked(email: str) -> str:
    """Enough for its owner to recognize it, without giving it to someone else."""
    name, _, domain = email.rpartition("@")
    return f"{name[:1]}***@{domain}"


async def use_link(token: str, chat_id: int) -> str | None:
    """
    Links the chat to the user the token was made for, and returns their masked e-mail address.
    None: unknown, expired or used token.
    """
    async with SessionLocal() as session:
        # Deleting the row is what makes the token single-use, even used twice at once.
        result = await session.execute(
            text(
                "DELETE FROM telegram_link_tokens t USING users u WHERE u.id = t.user_id "
                "AND t.token_hash = :hash AND t.expires_at > now() RETURNING u.id, u.email"
            ),
            {"hash": security.hash_token(token)},
        )
        user = result.one_or_none()
        if user is None:
            return None
        await store.save(session, user.id, SLUG, TokenSet(access_token=str(chat_id)))
        return masked(user.email)


async def disconnect_user(session: AsyncSession, user: uuid.UUID) -> bool:
    """Forgets the user's chat, and the link they may not have opened yet. False: no chat."""
    # The link first: if it is being used right now, this waits, then the chat it linked goes too.
    await session.execute(
        text("DELETE FROM telegram_link_tokens WHERE user_id = :user"), {"user": user}
    )
    return await store.delete(session, user, SLUG)


async def disconnect_chat(chat_id: int) -> None:
    """Forgets the chat in every account it is linked to."""
    async with SessionLocal() as session:
        await session.execute(
            text(
                "DELETE FROM subscriptions WHERE access_token = :chat "
                "AND service_id = (SELECT id FROM services WHERE slug = :slug)"
            ),
            {"chat": str(chat_id), "slug": SLUG},
        )
        await session.commit()
