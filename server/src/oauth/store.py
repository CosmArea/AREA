"""The tokens of the services each user connected, in the subscriptions table.

The tokens are stored as they are until encryption at rest (#12) lands.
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


async def connected(session: AsyncSession, user_id: uuid.UUID) -> set[str]:
    """The slugs of the services this user connected."""
    result = await session.execute(
        text(
            "SELECT s.slug FROM subscriptions sub JOIN services s ON s.id = sub.service_id "
            "WHERE sub.user_id = :user"
        ),
        {"user": user_id},
    )
    return {row[0] for row in result}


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
