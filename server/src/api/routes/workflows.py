import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import bindparam, text
from sqlalchemy.dialects.postgresql import JSONB

from src.api.deps import CurrentUser, Session
from src.workflows import ParseError, Workflow

router = APIRouter(prefix="/workflows", tags=["workflows"])

type Responses = dict[int | str, dict[str, Any]]

NOT_FOUND: Responses = {404: {"description": "No such workflow for this user"}}
UNAUTHORIZED: Responses = {401: {"description": "Missing, invalid or expired token"}}
INVALID: Responses = {
    400: {"description": "The .awkfl definition is refused, the detail names why"}
}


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


def check(definition: dict[str, Any]) -> None:
    """Loads the definition in the engine, which refuses any invalid workflow."""
    try:
        Workflow.from_data(definition)
    except ParseError as err:
        raise HTTPException(400, f"Invalid workflow: {err.base}") from None


def with_definition(sql: str) -> Any:
    return text(sql).bindparams(bindparam("definition", type_=JSONB))
