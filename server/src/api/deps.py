import uuid
from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src import security
from src.db.session import get_session

Session = Annotated[AsyncSession, Depends(get_session)]
bearer = HTTPBearer(auto_error=False)


async def current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    session: Session,
) -> uuid.UUID:
    """The id of the confirmed user behind the bearer token, or 401."""
    user_id = security.read_access_token(credentials.credentials) if credentials else None
    if user_id is not None:
        found = await session.execute(
            text("SELECT 1 FROM users WHERE id = :id AND confirmed_at IS NOT NULL"),
            {"id": user_id},
        )
        if found.first() is not None:
            return user_id
    raise HTTPException(401, "Not authenticated", headers={"WWW-Authenticate": "Bearer"})


CurrentUser = Annotated[uuid.UUID, Depends(current_user)]
