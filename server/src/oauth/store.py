"""The tokens of the services each user connected, in the subscriptions table.

The tokens are stored as they are until encryption at rest (#12) lands.

A row without an access token is a connection the service refused (access revoked, refresh token
expired): the user has to connect again. A deleted row is a service the user disconnected.
"""

import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from .tokens import TokenSet


async def save(session: AsyncSession, user_id: uuid.UUID, slug: str, tokens: TokenSet) -> None:
    """Stores the tokens, replacing those of an earlier connection to the same service."""
    await session.execute(
        text(
            "INSERT INTO subscriptions (user_id, service_id, access_token, refresh_token, expires_at) "
            "SELECT :user, id, :access, :refresh, :expires FROM services WHERE slug = :slug "
            "ON CONFLICT (user_id, service_id) DO UPDATE SET "
            "access_token = EXCLUDED.access_token, refresh_token = EXCLUDED.refresh_token, "
            "expires_at = EXCLUDED.expires_at, created_at = now()"
        ),
        {
            "user": user_id,
            "slug": slug,
            "access": tokens.access_token,
            "refresh": tokens.refresh_token,
            "expires": tokens.expires_at,
        },
    )
    await session.commit()


async def connections(session: AsyncSession, user_id: uuid.UUID) -> dict[str, bool]:
    """The services this user connected, by slug: False when they have to connect again."""
    result = await session.execute(
        text(
            "SELECT s.slug, sub.access_token IS NOT NULL FROM subscriptions sub "
            "JOIN services s ON s.id = sub.service_id WHERE sub.user_id = :user"
        ),
        {"user": user_id},
    )
    return {slug: active for slug, active in result}


async def forget_refused(session: AsyncSession, user_id: uuid.UUID, slug: str, token: str) -> bool:
    """
    Forgets the tokens the service refused, so the user is asked to connect again. False when
    `token` is no longer the stored one: a run that started before a reconnection or a refresh
    must not erase the new tokens.
    """
    result = await session.execute(
        text(
            "UPDATE subscriptions SET access_token = NULL, refresh_token = NULL, expires_at = NULL "
            "WHERE user_id = :user AND access_token = :token "
            "AND service_id = (SELECT id FROM services WHERE slug = :slug) RETURNING id"
        ),
        {"user": user_id, "slug": slug, "token": token},
    )
    await session.commit()
    return result.first() is not None


async def delete(session: AsyncSession, user_id: uuid.UUID, slug: str) -> bool:
    """Forgets the tokens of this service for this user. False when it was not connected."""
    result = await session.execute(
        text(
            "DELETE FROM subscriptions WHERE user_id = :user "
            "AND service_id = (SELECT id FROM services WHERE slug = :slug) RETURNING id"
        ),
        {"user": user_id, "slug": slug},
    )
    await session.commit()
    return result.first() is not None
