"""Connects Telegram with a link to the AREA bot (link.py), since Telegram has no OAuth2."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.oauth.connection import ServiceConnection, ServiceUnavailableError
from src.services.telegram import reaction
from src.services.telegram.client import TelegramError
from src.services.telegram.link import disconnect_user, new_link


class TelegramConnection(ServiceConnection):
    def available(self) -> bool:
        return reaction.shared_client() is not None

    async def start(self, session: AsyncSession, user: uuid.UUID) -> str | None:
        client = reaction.shared_client()
        if client is None:
            return None
        try:
            return await new_link(session, user, client)
        except TelegramError:
            raise ServiceUnavailableError("Telegram did not answer") from None

    async def disconnect(self, session: AsyncSession, user: uuid.UUID) -> bool:
        return await disconnect_user(session, user)
