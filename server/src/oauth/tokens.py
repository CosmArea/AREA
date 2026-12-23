"""Asks the provider for tokens: with an authorization code, then with the refresh token.

The client secret and the tokens are never logged, and errors only carry the provider's error
code, never the request.
"""

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from pydantic import BaseModel

from .providers import Provider

TIMEOUT_SECONDS = 10


class TokenSet(BaseModel):
    access_token: str
    refresh_token: str | None = None
    expires_at: datetime | None = None


class OAuthRefusedError(Exception):
    """The provider refused the code or the refresh token. `code` is its OAuth2 error code."""

    def __init__(self, provider: Provider, what: str, code: str) -> None:
        super().__init__(f"{provider.name} refused the {what}: {code}")
        self.code = code


class OAuthUnavailableError(Exception):
    """The provider did not answer, or answered something unexpected."""


def http_client() -> httpx.AsyncClient:
    """Replaced in tests by a client on a fake provider."""
    return httpx.AsyncClient(timeout=TIMEOUT_SECONDS)


async def exchange_code(provider: Provider, code: str) -> TokenSet:
    form = {
        "code": code,
        "redirect_uri": provider.redirect_uri,
        "grant_type": "authorization_code",
    }
    return await _request_tokens(provider, form, "code")


async def refresh(provider: Provider, refresh_token: str) -> TokenSet:
    """New tokens. Without a new refresh token in the answer, the current one stays valid."""
    form = {"refresh_token": refresh_token, "grant_type": "refresh_token"}
    return await _request_tokens(provider, form, "refresh token")


async def _request_tokens(provider: Provider, form: dict[str, str], what: str) -> TokenSet:
    form = form | {"client_id": provider.client_id, "client_secret": provider.client_secret}
    try:
        async with http_client() as http:
            response = await http.post(
                provider.token_url, data=form, headers={"Accept": "application/json"}
            )
        body: Any = response.json()
    except (httpx.HTTPError, ValueError) as err:
        raise OAuthUnavailableError(
            f"{provider.name} did not answer: {type(err).__name__}"
        ) from None

    if not isinstance(body, dict):
        raise OAuthUnavailableError(f"{provider.name} answered {response.status_code}")
    if "error" in body:
        # GitHub answers 200 with an error field, others answer 400: both mean a refusal.
        raise OAuthRefusedError(provider, what, str(body["error"]))
    if response.status_code != 200 or not isinstance(body.get("access_token"), str):
        raise OAuthUnavailableError(f"{provider.name} answered {response.status_code}")

    expires_in = body.get("expires_in")
    return TokenSet(
        access_token=body["access_token"],
        refresh_token=body.get("refresh_token"),
        expires_at=(
            datetime.now(UTC) + timedelta(seconds=int(expires_in))
            if isinstance(expires_in, int)
            else None
        ),
    )
