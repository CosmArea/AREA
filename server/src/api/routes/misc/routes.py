##
## EPITECH PROJECT, 2026
## CosmArea - api.routes.misc module
## File description:
## routes file
##

from sqlalchemy import text

from src.db.session import engine
from src.workflows.event import WORKFLOW_EVENTS
from src.workflows.reaction import WORKFLOW_REACTIONS
from .responses import *
from .requests import *
from .router import *


__all__ = []


@router.get("/health")
async def health() -> HealthResponse:
    async with engine.connect() as conn:
        await conn.execute(text("SELECT 1"))
    return HealthResponse(**{
        "status": "ok"
    })

@router.get("/about.json")
async def about() -> AboutResponse:
    return AboutResponse(**{
        "events": [{"name": name} for name, event in WORKFLOW_EVENTS],
        "reactions": [{"name": name} for name, reaction in WORKFLOW_REACTIONS],
    })
