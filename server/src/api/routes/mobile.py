import uuid
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlalchemy import text

from src.api.deps import CurrentUser, Session
from src.api.schemas import Message, error
from src.services.area_mobile import presses

router = APIRouter(prefix="/mobile", tags=["mobile"])

BUTTON = "area_mobile.button_pressed"


def trigger_of(definition: dict[str, Any]) -> str | None:
    start = next(
        (node for node in definition.get("nodes", []) if node.get("control") == "start"), None
    )
    return start.get("event-type") if start else None


@router.post(
    "/workflows/{workflow_id}/press",
    status_code=202,
    responses={
        401: error("Missing, invalid or expired token"),
        404: error("No such workflow for this user"),
        409: error("The workflow is off, or its trigger is not the mobile Run button"),
    },
)
async def press(workflow_id: uuid.UUID, user: CurrentUser, session: Session) -> Message:
    """Presses the Run button of a workflow that starts with area_mobile.button_pressed."""
    result = await session.execute(
        text("SELECT enabled, definition FROM workflows WHERE id = :id AND user_id = :user"),
        {"id": workflow_id, "user": user},
    )
    row = result.first()
    if row is None:
        raise HTTPException(404, "Workflow not found")
    if trigger_of(row.definition) != BUTTON:
        raise HTTPException(409, "This workflow doesn't start with the mobile Run button")
    if not row.enabled:
        raise HTTPException(409, "This workflow is off: turn it on first")
    presses.press(workflow_id)
    return Message(detail="Pressed: the workflow starts within a few seconds")
