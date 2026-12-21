import hashlib
import os
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

JWT_SECRET = os.environ["JWT_SECRET"]
TOKEN_LIFETIME = timedelta(hours=1)

hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return hasher.hash(password)


def check_password(password_hash: str, password: str) -> bool:
    try:
        return hasher.verify(password_hash, password)
    except VerificationError:
        return False


def new_confirmation_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_access_token(user_id: uuid.UUID) -> str:
    expires = datetime.now(UTC) + TOKEN_LIFETIME
    return jwt.encode({"sub": str(user_id), "exp": expires}, JWT_SECRET, algorithm="HS256")


def read_access_token(token: str) -> uuid.UUID | None:
    """Returns the user id of a valid, unexpired token, or None."""
    try:
        claims = jwt.decode(
            token, JWT_SECRET, algorithms=["HS256"], options={"require": ["exp", "sub"]}
        )
        return uuid.UUID(claims["sub"])
    except jwt.InvalidTokenError, ValueError:
        return None


OAUTH_STATE_LIFETIME = timedelta(minutes=10)


def create_oauth_state(user_id: uuid.UUID, service: str) -> str:
    """
    The `state` of an OAuth2 authorization: it tells the callback which user started it, for
    which service, and expires quickly. Its audience keeps it from being used as a login token,
    and a login token from being used as a state.
    """
    expires = datetime.now(UTC) + OAUTH_STATE_LIFETIME
    claims = {
        "sub": str(user_id),
        "aud": f"oauth:{service}",
        "exp": expires,
        "jti": secrets.token_urlsafe(16),
    }
    return jwt.encode(claims, JWT_SECRET, algorithm="HS256")


def read_oauth_state(state: str, service: str) -> uuid.UUID | None:
    """The user who started this service's authorization, or None if the state is not valid."""
    try:
        claims = jwt.decode(
            state,
            JWT_SECRET,
            algorithms=["HS256"],
            audience=f"oauth:{service}",
            options={"require": ["exp", "sub", "aud"]},
        )
        return uuid.UUID(claims["sub"])
    except jwt.InvalidTokenError, ValueError:
        return None


def create_login_state(service: str) -> str:
    """
    The `state` of a login through a service: nobody is logged in yet, so it names no user. Its
    audience tells the shared callback that it ends a login, not a service connection.
    """
    expires = datetime.now(UTC) + OAUTH_STATE_LIFETIME
    claims = {"aud": f"login:{service}", "exp": expires, "jti": secrets.token_urlsafe(16)}
    return jwt.encode(claims, JWT_SECRET, algorithm="HS256")


def is_login_state(state: str, service: str) -> bool:
    try:
        jwt.decode(
            state,
            JWT_SECRET,
            algorithms=["HS256"],
            audience=f"login:{service}",
            options={"require": ["exp", "aud"]},
        )
        return True
    except jwt.InvalidTokenError:
        return False
