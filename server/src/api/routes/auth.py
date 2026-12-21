import logging
import os
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src import security
from src.api.schemas import Message, error
from src.db.session import get_session

router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger(__name__)

Session = Annotated[AsyncSession, Depends(get_session)]

# Checked against when the email is unknown, so a login takes the same time either way.
DUMMY_PASSWORD_HASH = security.hash_password(security.new_confirmation_token())


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class ConfirmBody(BaseModel):
    token: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105 (not a password)


def confirmation_required() -> bool:
    """
    Off by default: no email is sent yet, so accounts are confirmed at registration.
    shortcut: REQUIRE_EMAIL_CONFIRMATION=true brings the confirmation back, read from the logs,
    until the server sends emails.
    """
    return os.getenv("REQUIRE_EMAIL_CONFIRMATION", "false").strip().lower() == "true"


@router.post("/register", status_code=201, responses={409: error("Email already used")})
async def register(body: Credentials, session: Session) -> Message:
    confirm = confirmation_required()
    token = security.new_confirmation_token()
    # The unique index on lower(email) is the only check: a SELECT before the INSERT would let
    # two requests with the same email both pass it.
    try:
        await session.execute(
            text(
                "INSERT INTO users (email, password_hash, confirmation_token_hash, confirmed_at) "
                "VALUES (:email, :password_hash, :token_hash, "
                "CASE WHEN :confirm THEN NULL ELSE now() END)"
            ),
            {
                "email": body.email,
                "password_hash": security.hash_password(body.password),
                "token_hash": security.hash_token(token) if confirm else None,
                "confirm": confirm,
            },
        )
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(409, "Email already used") from None

    if not confirm:
        return Message(detail="Account created, you can log in")
    # No email sending yet: the confirmation token is written to the server logs.
    logger.warning("Confirmation token for %s: %s", body.email, token)
    return Message(detail="Account created, check your email to confirm it")


@router.post("/confirm", responses={400: error("Invalid token")})
async def confirm(body: ConfirmBody, session: Session) -> Message:
    result = await session.execute(
        text(
            "UPDATE users SET confirmed_at = now(), confirmation_token_hash = NULL "
            "WHERE confirmation_token_hash = :token_hash RETURNING id"
        ),
        {"token_hash": security.hash_token(body.token)},
    )
    if result.first() is None:
        raise HTTPException(400, "Invalid token")

    await session.commit()
    return Message(detail="Account confirmed")


@router.post(
    "/login",
    responses={
        401: error("Wrong email or password"),
        403: error("Account not confirmed"),
    },
)
async def login(body: Credentials, session: Session) -> TokenResponse:
    result = await session.execute(
        text(
            "SELECT id, password_hash, confirmed_at FROM users WHERE lower(email) = lower(:email)"
        ),
        {"email": body.email},
    )
    user = result.first()
    # Argon2 runs even for an unknown email, so the response time does not tell which emails
    # have an account.
    password_hash = user.password_hash if user else DUMMY_PASSWORD_HASH
    if not security.check_password(password_hash, body.password) or user is None:
        raise HTTPException(401, "Wrong email or password")
    if user.confirmed_at is None:
        raise HTTPException(403, "Account not confirmed")

    return TokenResponse(access_token=security.create_access_token(user.id))
