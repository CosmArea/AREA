"""How a user connects a service. Each service package declares its own in its INFO, so the routes
(src/api/routes/connections.py) never name a service.
"""

import uuid
from abc import ABC, abstractmethod
from urllib.parse import urlencode

from sqlalchemy.ext.asyncio import AsyncSession

from src import security
from src.oauth import providers, store

__all__ = ["OAuth2Connection", "ServiceConnection", "ServiceUnavailableError"]


class ServiceUnavailableError(Exception):
    """The service did not answer. The message is shown to the user."""


class ServiceConnection(ABC):
    def __init__(self, slug: str) -> None:
        self.slug = slug

    @abstractmethod
    def available(self) -> bool:
        """Whether this server has the settings the service needs."""

    @abstractmethod
    async def start(self, session: AsyncSession, user: uuid.UUID) -> str | None:
        """The page where the user connects the service, or None when it is not available."""

    async def disconnect(self, session: AsyncSession, user: uuid.UUID) -> bool:
        """Forgets this user's access to the service. False when it was not connected."""
        return await store.delete(session, user, self.slug)


class OAuth2Connection(ServiceConnection):
    """A service of src/oauth/providers.py: it sends the user back to /services/{slug}/callback."""

    def available(self) -> bool:
        return providers.provider(self.slug) is not None

    async def start(self, session: AsyncSession, user: uuid.UUID) -> str | None:
        provider = providers.provider(self.slug)
        if provider is None:
            return None
        query = {
            "client_id": provider.client_id,
            "redirect_uri": provider.redirect_uri,
            "scope": provider.scopes,
            "state": security.create_oauth_state(user, provider.slug),
            "allow_signup": "false",
        }
        return f"{provider.authorize_url}?{urlencode(query)}"
