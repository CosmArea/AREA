import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src import security
from src.db.session import get_session

router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger(__name__)

Session = Annotated[AsyncSession, Depends(get_session)]


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class ConfirmBody(BaseModel):
    token: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105 (not a password)


@router.post("/register", status_code=201, responses={409: {"description": "Email already used"}})
async def register(body: Credentials, session: Session) -> dict[str, str]:
    existing = await session.execute(
        text("SELECT id FROM users WHERE lower(email) = lower(:email)"),
        {"email": body.email},
    )
    if existing.first():
        raise HTTPException(409, "Email already used")

    token = security.new_confirmation_token()
    await session.execute(
        text(
            "INSERT INTO users (email, password_hash, confirmation_token_hash) "
            "VALUES (:email, :password_hash, :token_hash)"
        ),
        {
            "email": body.email,
            "password_hash": security.hash_password(body.password),
            "token_hash": security.hash_token(token),
        },
    )
    await session.commit()

    # No email sending yet: the confirmation token is written to the server logs.
    logger.warning("Confirmation token for %s: %s", body.email, token)
    return {"detail": "Account created, check your email to confirm it"}


@router.post("/confirm", responses={400: {"description": "Invalid token"}})
async def confirm(body: ConfirmBody, session: Session) -> dict[str, str]:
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
    return {"detail": "Account confirmed"}


@router.post(
    "/login",
    responses={
        401: {"description": "Wrong email or password"},
        403: {"description": "Account not confirmed"},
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
    if user is None or not security.check_password(user.password_hash, body.password):
        raise HTTPException(401, "Wrong email or password")
    if user.confirmed_at is None:
        raise HTTPException(403, "Account not confirmed")

    return TokenResponse(access_token=security.create_access_token(user.id))
