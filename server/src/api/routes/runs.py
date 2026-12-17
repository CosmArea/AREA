import uuid
from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import text

from src.api.deps import CurrentUser, Session

router = APIRouter(prefix="/workflows", tags=["runs"])

LAST_RUNS = 50


class RunOut(BaseModel):
    id: uuid.UUID
    status: Literal["pending", "running", "success", "failed"]
    started_at: datetime
    finished_at: datetime | None
    payload: Any = None
    error: str | None
