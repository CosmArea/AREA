import uuid
from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import text

from src.api.deps import CurrentUser, Session
from src.api.schemas import error

router = APIRouter(tags=["runs"])

LAST_RUNS = 50
UNAUTHORIZED: dict[int | str, dict[str, Any]] = {401: error("Missing, invalid or expired token")}


class RunOut(BaseModel):
    id: uuid.UUID
    status: Literal["pending", "running", "success", "failed"]
    started_at: datetime
    finished_at: datetime | None
    payload: Any = None
    error: str | None


class UserRunOut(RunOut):
    workflow_id: uuid.UUID
    workflow_name: str


class RunCounts(BaseModel):
    success: int
    failed: int


class RecentRuns(BaseModel):
    runs: list[UserRunOut]
    last_24h: RunCounts


@router.get(
    "/workflows/{workflow_id}/runs",
    responses=UNAUTHORIZED | {404: error("No such workflow for this user")},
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
            "SELECT r.id, r.status, r.started_at, r.finished_at, r.payload, r.error FROM runs r "
            "WHERE r.workflow_id = :id ORDER BY r.started_at DESC LIMIT :limit"
        ),
        {"id": workflow_id, "limit": LAST_RUNS},
    )
    return [RunOut.model_validate(row._asdict()) for row in result]


@router.get("/runs", responses=UNAUTHORIZED)
async def recent_runs(
    user: CurrentUser,
    session: Session,
    limit: int = Query(10, ge=1, le=LAST_RUNS),
) -> RecentRuns:
    """The last runs of all the user's workflows, newest first, and how the last 24 hours went."""
    runs = await session.execute(
        text(
            "SELECT r.id, r.status, r.started_at, r.finished_at, r.payload, r.error, "
            "w.id AS workflow_id, w.name AS workflow_name "
            "FROM runs r JOIN workflows w ON w.id = r.workflow_id "
            "WHERE w.user_id = :user ORDER BY r.started_at DESC LIMIT :limit"
        ),
        {"user": user, "limit": limit},
    )
    counts = await session.execute(
        text(
            "SELECT count(*) FILTER (WHERE r.status = 'success') AS success, "
            "count(*) FILTER (WHERE r.status = 'failed') AS failed "
            "FROM runs r JOIN workflows w ON w.id = r.workflow_id "
            "WHERE w.user_id = :user AND r.started_at > now() - interval '24 hours'"
        ),
        {"user": user},
    )
    return RecentRuns(
        runs=[UserRunOut.model_validate(row._asdict()) for row in runs],
        last_24h=RunCounts.model_validate(counts.one()._asdict()),
    )
