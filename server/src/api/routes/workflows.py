import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import bindparam, text
from sqlalchemy.dialects.postgresql import JSONB

from src.api.deps import CurrentUser, Session
from src.api.schemas import error
from src.workflows import ParseError, Workflow, WorkflowValidationError, resolve_for_save

router = APIRouter(prefix="/workflows", tags=["workflows"])

type Responses = dict[int | str, dict[str, Any]]

NOT_FOUND: Responses = {404: error("No such workflow for this user")}
UNAUTHORIZED: Responses = {401: error("Missing, invalid or expired token")}
INVALID: Responses = {400: error("The .awkfl definition is refused, the detail names why")}


class WorkflowIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    enabled: bool = True
    definition: dict[str, Any] = Field(description="The workflow as an .awkfl document")


class WorkflowSummary(BaseModel):
    id: uuid.UUID
    name: str
    enabled: bool
    created_at: datetime
    updated_at: datetime


class WorkflowOut(WorkflowSummary):
    definition: dict[str, Any]


def load(definition: dict[str, Any]) -> Workflow:
    """Loads the definition in the engine, which refuses any invalid workflow."""
    try:
        return Workflow.from_data(definition)
    except ParseError as err:
        raise HTTPException(400, f"Invalid workflow: {err.base}") from None


async def resolve(
    workflow: Workflow, definition: dict[str, Any], stored_definition: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Resolves the trigger's config at save time; refuses the save on a resolution error."""
    try:
        return await resolve_for_save(workflow, definition, stored_definition)
    except WorkflowValidationError as err:
        raise HTTPException(400, f"Invalid workflow: {err}") from None


def with_definition(sql: str) -> Any:
    return text(sql).bindparams(bindparam("definition", type_=JSONB))


@router.post("", status_code=201, responses=UNAUTHORIZED | INVALID)
async def create_workflow(body: WorkflowIn, user: CurrentUser, session: Session) -> WorkflowOut:
    workflow = load(body.definition)
    definition = await resolve(workflow, body.definition)
    result = await session.execute(
        with_definition(
            "INSERT INTO workflows (user_id, name, enabled, definition) "
            "VALUES (:user, :name, :enabled, :definition) "
            "RETURNING id, name, enabled, created_at, updated_at, definition"
        ),
        {"user": user, **body.model_dump(), "definition": definition},
    )
    await session.commit()
    return WorkflowOut.model_validate(result.one()._asdict())


@router.get("", responses=UNAUTHORIZED)
async def list_workflows(user: CurrentUser, session: Session) -> list[WorkflowSummary]:
    result = await session.execute(
        text(
            "SELECT id, name, enabled, created_at, updated_at FROM workflows WHERE user_id = :user ORDER BY created_at"
        ),
        {"user": user},
    )
    return [WorkflowSummary.model_validate(row._asdict()) for row in result]


@router.get("/{workflow_id}", responses=UNAUTHORIZED | NOT_FOUND)
async def get_workflow(workflow_id: uuid.UUID, user: CurrentUser, session: Session) -> WorkflowOut:
    result = await session.execute(
        text(
            "SELECT id, name, enabled, created_at, updated_at, definition FROM workflows "
            "WHERE id = :id AND user_id = :user"
        ),
        {"id": workflow_id, "user": user},
    )
    row = result.first()
    if row is None:
        raise HTTPException(404, "Workflow not found")
    return WorkflowOut.model_validate(row._asdict())


@router.put("/{workflow_id}", responses=UNAUTHORIZED | NOT_FOUND | INVALID)
async def replace_workflow(
    workflow_id: uuid.UUID, body: WorkflowIn, user: CurrentUser, session: Session
) -> WorkflowOut:
    # Read the stored definition first: the trigger is only resolved again when it changed,
    # so toggling or renaming a workflow never needs the third-party API to answer.
    existing = await session.execute(
        text("SELECT definition FROM workflows WHERE id = :id AND user_id = :user"),
        {"id": workflow_id, "user": user},
    )
    row = existing.first()
    if row is None:
        raise HTTPException(404, "Workflow not found")
    stored_definition = row._asdict()["definition"]
    workflow = load(body.definition)
    definition = await resolve(workflow, body.definition, stored_definition)
    result = await session.execute(
        with_definition(
            "UPDATE workflows SET name = :name, enabled = :enabled, definition = :definition, "
            "updated_at = now() WHERE id = :id AND user_id = :user "
            "RETURNING id, name, enabled, created_at, updated_at, definition"
        ),
        {"id": workflow_id, "user": user, **body.model_dump(), "definition": definition},
    )
    row = result.first()
    if row is None:
        raise HTTPException(404, "Workflow not found")
    await session.commit()
    return WorkflowOut.model_validate(row._asdict())


@router.delete("/{workflow_id}", status_code=204, responses=UNAUTHORIZED | NOT_FOUND)
async def delete_workflow(workflow_id: uuid.UUID, user: CurrentUser, session: Session) -> Response:
    result = await session.execute(
        text("DELETE FROM workflows WHERE id = :id AND user_id = :user RETURNING id"),
        {"id": workflow_id, "user": user},
    )
    if result.first() is None:
        raise HTTPException(404, "Workflow not found")
    await session.commit()
    return Response(status_code=204)
