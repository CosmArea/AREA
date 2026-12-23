"""Service connections (start, callback, list, disconnect), and logging in with GitHub.

Each service says how it is connected in its INFO (src/oauth/connection.py).
"""

import os
from typing import Any
from urllib.parse import urlencode

from fastapi import APIRouter, HTTPException, Query, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

from src import security
from src.api.deps import CurrentUser, Session
from src.api.schemas import Message, error
from src.oauth import identity, providers, store
from src.oauth.connection import ServiceUnavailableError
from src.oauth.tokens import OAuthRefusedError, OAuthUnavailableError, exchange_code
from src.services import SERVICES

router = APIRouter(prefix="/services", tags=["services"])
login_router = APIRouter(prefix="/auth", tags=["auth"])

type Responses = dict[int | str, dict[str, Any]]

UNAUTHORIZED: Responses = {401: error("Missing, invalid or expired token")}
UNKNOWN: Responses = {404: error("Unknown service, or not configured on this server")}


# The services a user connects, by slug.
CONNECTIONS = {info.slug: info.connection for info in SERVICES if info.connection}


class Connection(BaseModel):
    slug: str
    name: str
    available: bool
    connected: bool
    needs_reconnect: bool


class AuthorizeUrl(BaseModel):
    authorize_url: str


def configured(slug: str) -> providers.Provider:
    provider = providers.provider(slug)
    if provider is None:
        raise HTTPException(404, "Unknown service")
    return provider


@router.get("", responses=UNAUTHORIZED)
async def list_connections(user: CurrentUser, session: Session) -> list[Connection]:
    """
    The services a user connects, and whether this user connected each of them.
    `needs_reconnect`: the service refused the access it gave, the user has to connect again.
    """
    connections = await store.connections(session, user)
    return [
        Connection(
            slug=info.slug,
            name=info.name,
            available=info.connection.available(),
            connected=connections.get(info.slug) is True,
            needs_reconnect=connections.get(info.slug) is False,
        )
        for info in SERVICES
        if info.connection
    ]


@router.get(
    "/{service}/connect",
    responses=UNAUTHORIZED | UNKNOWN | {502: error("The service did not answer")},
)
async def connect(service: str, user: CurrentUser, session: Session) -> AuthorizeUrl:
    """
    The page where the user connects the service: its authorization page, or a link to its bot that
    works once. Open it in a browser.
    """
    connection = CONNECTIONS.get(service)
    try:
        url = await connection.start(session, user) if connection else None
    except ServiceUnavailableError as err:
        raise HTTPException(502, str(err)) from None
    if url is None:
        raise HTTPException(404, "Unknown service")
    return AuthorizeUrl(authorize_url=url)


@login_router.get("/github", responses=UNKNOWN)
async def github_login() -> AuthorizeUrl:
    """
    Starts logging in with GitHub: open this page in the browser. GitHub sends the user back to the
    web client's /login page, with `#token=<access token>` or `#error=<reason>`.
    """
    provider = configured("github")
    query = {
        "client_id": provider.client_id,
        "redirect_uri": provider.redirect_uri,
        # Only what identifies the account: its id (any token reads it) and its verified email.
        "scope": "user:email",
        "state": security.create_login_state(provider.slug),
    }
    return AuthorizeUrl(authorize_url=f"{provider.authorize_url}?{urlencode(query)}")


def back_to_login(**fragment: str) -> RedirectResponse:
    """
    Back to the web client's login page, only ever FRONTEND_URL. The token goes in the fragment,
    which browsers never send to a server, so it stays out of logs and Referer headers.
    """
    frontend = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
    return RedirectResponse(f"{frontend}/login#{urlencode(fragment)}", status_code=303)


async def finish_login(
    provider: providers.Provider, session: Session, code: str | None, refused: str | None
) -> RedirectResponse:
    if refused is not None or not code:
        return back_to_login(error="refused")
    try:
        tokens = await exchange_code(provider, code)
        subject, email = await identity.github_identity(tokens.access_token)
        user = await identity.account_for(session, provider.slug, subject, email)
    except OAuthRefusedError:
        return back_to_login(error="refused")
    except OAuthUnavailableError:
        return back_to_login(error="unavailable")
    except identity.NoVerifiedEmailError:
        return back_to_login(error="no_email")
    except identity.EmailTakenError:
        return back_to_login(error="email_taken")
    # The login token is not kept: login and service connections stay apart (#23). The user
    # connects the GitHub service from Services, as any other service.
    return back_to_login(token=security.create_access_token(user))


@router.get(
    "/{service}/callback",
    response_model=Message,
    responses=UNKNOWN
    | {
        303: {"description": "A login with GitHub ends: back to the web client's /login page"},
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
) -> Message | Response:
    """
    Where the service sends the user back: stores the tokens for the user who started the
    connection, or ends a login with GitHub.
    """
    provider = configured(service)
    if state and security.is_login_state(state, provider.slug):
        return await finish_login(provider, session, code, refused)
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
    """Forgets this user's access to the service. Revoke AREA on the service's side too."""
    connection = CONNECTIONS.get(service)
    if connection is None or not await connection.disconnect(session, user):
        raise HTTPException(404, "Service not connected")
    return Response(status_code=204)
