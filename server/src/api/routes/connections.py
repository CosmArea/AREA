"""OAuth2 service connections: start the authorization, receive the callback, list, disconnect."""

from typing import Any
from urllib.parse import urlencode

from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel

from src import security
from src.api.deps import CurrentUser, Session
from src.api.schemas import Message, error
from src.oauth import providers, store
from src.oauth.tokens import OAuthRefusedError, OAuthUnavailableError, exchange_code

router = APIRouter(prefix="/services", tags=["services"])

type Responses = dict[int | str, dict[str, Any]]

UNAUTHORIZED: Responses = {401: error("Missing, invalid or expired token")}
UNKNOWN: Responses = {404: error("Unknown service, or not configured on this server")}


class Connection(BaseModel):
    slug: str
    name: str
    available: bool
    connected: bool


class AuthorizeUrl(BaseModel):
    authorize_url: str


def configured(slug: str) -> providers.Provider:
    provider = providers.provider(slug)
    if provider is None:
        raise HTTPException(404, "Unknown service")
    return provider


@router.get("", responses=UNAUTHORIZED)
async def list_connections(user: CurrentUser, session: Session) -> list[Connection]:
    """The services connected with OAuth2, and whether this user connected each of them."""
    connected = await store.connected(session, user)
    result = []
    for slug, factory in providers.KNOWN.items():
        provider = factory()
        result.append(
            Connection(
                slug=slug,
                name=provider.name if provider else slug,
                available=provider is not None,
                connected=slug in connected,
            )
        )
    return result


@router.get("/{service}/connect", responses=UNAUTHORIZED | UNKNOWN)
async def connect(service: str, user: CurrentUser) -> AuthorizeUrl:
    """The page where the user authorizes AREA on the service. Open it in a browser."""
    provider = configured(service)
    query = {
        "client_id": provider.client_id,
        "redirect_uri": provider.redirect_uri,
        "scope": provider.scopes,
        "state": security.create_oauth_state(user, provider.slug),
        "allow_signup": "false",
    }
    return AuthorizeUrl(authorize_url=f"{provider.authorize_url}?{urlencode(query)}")


@router.get(
    "/{service}/callback",
    responses=UNKNOWN
    | {
        400: error("Authorization refused, expired or not started by AREA"),
        502: error("The service did not answer"),
    },
)
async def callback(
    service: str,
    session: Session,
    code: str | None = None,
    state: str | None = None,
    refused: str | None = Query(None, alias="error"),
) -> Message:
    """Where the service sends the user back: stores the tokens for the user who started it."""
    provider = configured(service)
    user = security.read_oauth_state(state, provider.slug) if state else None
    if user is None:
        raise HTTPException(400, "Invalid or expired authorization, start it again")
    if refused is not None or not code:
        raise HTTPException(400, f"{provider.name} authorization refused")
    try:
        tokens = await exchange_code(provider, code)
    except OAuthRefusedError as err:
        raise HTTPException(400, str(err)) from None
    except OAuthUnavailableError as err:
        raise HTTPException(502, str(err)) from None
    await store.save(session, user, provider.slug, tokens)
    return Message(
        detail=f"{provider.name} is connected to your AREA account. You can close this page."
    )


@router.delete(
    "/{service}",
    status_code=204,
    responses=UNAUTHORIZED | {404: error("Unknown service, or not connected")},
)
async def disconnect(service: str, user: CurrentUser, session: Session) -> Response:
    """Forgets this user's tokens for the service. Revoke AREA on the service's side too."""
    if service not in providers.KNOWN or not await store.delete(session, user, service):
        raise HTTPException(404, "Service not connected")
    return Response(status_code=204)
