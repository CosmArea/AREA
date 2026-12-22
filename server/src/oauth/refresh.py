"""Refreshes the service tokens shortly before they expire, while the users are away.

Each connection is refreshed under a lock on its row: two server processes never send the same
refresh token, which some providers accept only once. The user has to connect again only when the
provider says the refresh token is no longer valid. After any other failure (provider down, wrong
client secret) the tokens are kept and tried again at the next pass. Tokens are never logged.
"""

import asyncio
import logging
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import text

from src.db.session import SessionLocal

from . import providers, tokens

log = logging.getLogger(__name__)

CHECK_SECONDS = 60
# Longer than a run (60 seconds by default), with a few passes left if the provider is down.
MARGIN = timedelta(minutes=5)


async def refresh_due() -> None:
    """Refreshes every token that expires within MARGIN, oldest first."""
    async with SessionLocal() as session:
        result = await session.execute(
            text(
                "SELECT id FROM subscriptions WHERE access_token IS NOT NULL "
                "AND expires_at < now() + CAST(:margin AS INTERVAL) ORDER BY expires_at"
            ),
            {"margin": MARGIN},
        )
        due = list(result.scalars())
    # shortcut: one at a time, so a provider that is down costs up to 10 seconds per connection;
    # refresh them concurrently when there are more than a few dozen.
    for connection in due:
        try:
            await _refresh(connection)
        except Exception:
            log.exception("could not refresh connection %s", connection)


async def _refresh(connection: uuid.UUID) -> None:
    async with SessionLocal.begin() as session:
        # Checked again under the lock: another process may have just refreshed it.
        result = await session.execute(
            text(
                "SELECT s.slug, sub.refresh_token, sub.expires_at FROM subscriptions sub "
                "JOIN services s ON s.id = sub.service_id "
                "WHERE sub.id = :id AND sub.access_token IS NOT NULL "
                "AND sub.expires_at < now() + CAST(:margin AS INTERVAL) "
                "FOR UPDATE OF sub SKIP LOCKED"
            ),
            {"id": connection, "margin": MARGIN},
        )
        row = result.first()
        provider = providers.provider(row.slug) if row else None
        if row is None or provider is None:
            return

        new = None
        if row.refresh_token is not None:
            try:
                new = await tokens.refresh(provider, row.refresh_token)
            except tokens.OAuthUnavailableError as err:
                log.warning("connection %s not refreshed, trying again: %s", connection, err)
                return
            except tokens.OAuthRefusedError as err:
                if err.code != "invalid_grant":
                    log.error("connection %s not refreshed, trying again: %s", connection, err)
                    return
                log.warning("connection %s has to be made again: %s", connection, err)
        elif row.expires_at > datetime.now(UTC):
            return  # nothing to refresh it with, but it still works
        else:
            log.warning("connection %s has to be made again: its token expired", connection)

        await session.execute(
            text(
                "UPDATE subscriptions SET access_token = :access, refresh_token = :refresh, "
                "expires_at = :expires WHERE id = :id"
            ),
            {
                "id": connection,
                "access": new.access_token if new else None,
                "refresh": (new.refresh_token or row.refresh_token) if new else None,
                "expires": new.expires_at if new else None,
            },
        )


async def forever() -> None:
    while True:
        try:
            await refresh_due()
        except Exception:
            log.exception("token refresh failed")
        await asyncio.sleep(CHECK_SECONDS)
