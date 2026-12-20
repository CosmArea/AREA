import uuid
from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import text

from src.api.deps import CurrentUser, Session
from src.api.schemas import error

router = APIRouter(prefix="/workflows", tags=["runs"])

LAST_RUNS = 50


class RunOut(BaseModel):
    id: uuid.UUID
    status: Literal["pending", "running", "success", "failed"]
    started_at: datetime
    finished_at: datetime | None
    payload: Any = None
    error: str | None


@router.get(
    "/{workflow_id}/runs",
    responses={
        401: error("Missing, invalid or expired token"),
        404: {"description": "No such workflow for this user"},
    },
)
async def list_runs(workflow_id: uuid.UUID, user: CurrentUser, session: Session) -> list[RunOut]:
    """The last runs of a workflow, newest first: what the product did and how it ended."""
    owned = await session.execute(
        text("SELECT 1 FROM workflows WHERE id = :id AND user_id = :user"),
        {"id": workflow_id, "user": user},
    )
    if owned.first() is None:
        raise HTTPException(404, "Workflow not found")
    result = await session.execute(
        text(
            "SELECT id, status, started_at, finished_at, payload, error FROM runs "
            "WHERE workflow_id = :id ORDER BY started_at DESC LIMIT :limit"
        ),
        {"id": workflow_id, "limit": LAST_RUNS},
    )
    return [RunOut.model_validate(row._asdict()) for row in result]
