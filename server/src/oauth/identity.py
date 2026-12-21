"""Logging in with GitHub: who the GitHub account is, and which AREA account it opens.

A GitHub account opens, in this order: the AREA account already linked to it, the account whose
email is the GitHub account's verified primary email (then linked), or a new account. GitHub
verified that email, so a new account is confirmed at once. It has no password of its own.
"""

import uuid
from typing import Any

import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src import security

from . import tokens
from .tokens import OAuthUnavailableError

API_URL = "https://api.github.com"
# GitHub refuses requests without a User-Agent. A generic name: no personal data in it.
HEADERS = {"Accept": "application/vnd.github+json", "User-Agent": "AREA-server"}


class NoVerifiedEmailError(Exception):
    """The GitHub account has no verified primary email to open an AREA account with."""


async def github_identity(access_token: str) -> tuple[str, str]:
    """The GitHub account's id and its verified primary email."""
    headers = HEADERS | {"Authorization": f"Bearer {access_token}"}
    try:
        async with tokens.http_client() as http:
            user = await http.get(f"{API_URL}/user", headers=headers)
            emails = await http.get(f"{API_URL}/user/emails", headers=headers)
        account: Any = user.json()
        addresses: Any = emails.json()
    except (httpx.HTTPError, ValueError) as err:
        raise OAuthUnavailableError(f"GitHub did not answer: {type(err).__name__}") from None
    if user.status_code != 200 or emails.status_code != 200 or not isinstance(addresses, list):
        raise OAuthUnavailableError(f"GitHub answered {user.status_code}, {emails.status_code}")
    primary = next(
        (
            entry["email"]
            for entry in addresses
            if isinstance(entry, dict) and entry.get("primary") and entry.get("verified")
        ),
        None,
    )
    if not isinstance(primary, str):
        raise NoVerifiedEmailError
    return str(account["id"]), primary


async def account_for(session: AsyncSession, provider: str, subject: str, email: str) -> uuid.UUID:
    """The AREA account this external account opens, linked or created on the way."""
    linked = await session.execute(
        text(
            "SELECT user_id FROM user_identities WHERE provider = :provider AND subject = :subject"
        ),
        {"provider": provider, "subject": subject},
    )
    user_id: uuid.UUID | None = linked.scalar_one_or_none()
    if user_id is not None:
        return user_id
    # Same verified email: the account owner proved it, so the accounts are linked and confirmed.
    found = await session.execute(
        text(
            "UPDATE users SET confirmed_at = coalesce(confirmed_at, now()), "
            "confirmation_token_hash = NULL WHERE lower(email) = lower(:email) RETURNING id"
        ),
        {"email": email},
    )
    user_id = found.scalar_one_or_none()
    if user_id is None:
        # No password of its own: an unguessable one keeps the password login closed.
        created = await session.execute(
            text(
                "INSERT INTO users (email, password_hash, confirmed_at) "
                "VALUES (:email, :hash, now()) RETURNING id"
            ),
            {"email": email, "hash": security.hash_password(security.new_confirmation_token())},
        )
        user_id = created.scalar_one()
    await session.execute(
        text(
            "INSERT INTO user_identities (provider, subject, user_id) "
            "VALUES (:provider, :subject, :user)"
        ),
        {"provider": provider, "subject": subject, "user": user_id},
    )
    await session.commit()
    return user_id
