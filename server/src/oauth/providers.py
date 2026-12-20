"""The services a user connects through OAuth2, and their settings.

A provider is on only when its client id and secret are set in the environment: without them the
server still starts, and the service answers 404 like an unknown one.
"""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Provider:
    slug: str
    name: str
    authorize_url: str
    token_url: str
    scopes: str
    client_id: str
    client_secret: str
    redirect_uri: str


def github() -> Provider | None:
    client_id = os.getenv("GITHUB_CLIENT_ID", "").strip()
    client_secret = os.getenv("GITHUB_CLIENT_SECRET", "").strip()
    if not client_id or not client_secret:
        return None
    return Provider(
        slug="github",
        name="GitHub",
        authorize_url="https://github.com/login/oauth/authorize",
        token_url="https://github.com/login/oauth/access_token",  # noqa: S106 (a URL)
        # public_repo: read and write the public repositories of the user (issues included).
        scopes=os.getenv("GITHUB_SCOPES", "public_repo").strip(),
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=os.getenv(
            "GITHUB_REDIRECT_URI", "http://localhost:8000/services/github/callback"
        ).strip(),
    )


# Every OAuth2 service the server knows, by slug. Read at each call, so tests can set the env.
KNOWN = {"github": github}


def provider(slug: str) -> Provider | None:
    """The provider of this slug, or None when it is unknown or not configured."""
    factory = KNOWN.get(slug)
    return factory() if factory else None
