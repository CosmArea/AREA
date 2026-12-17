"""What the runner reads and writes in the database: enabled workflows and their runs."""

import json
import uuid
from typing import Any, Literal

from sqlalchemy import Row, bindparam, text
from sqlalchemy.dialects.postgresql import JSONB

from src.db.session import SessionLocal


async def enabled_workflows() -> list[Row[Any]]:
    async with SessionLocal() as session:
        result = await session.execute(
            text("SELECT id, updated_at, definition FROM workflows WHERE enabled")
        )
        return list(result)


async def start_run(workflow_id: uuid.UUID) -> uuid.UUID:
    async with SessionLocal() as session:
        result = await session.execute(
            text("INSERT INTO runs (workflow_id, status) VALUES (:id, 'running') RETURNING id"),
            {"id": workflow_id},
        )
        await session.commit()
        run_id: uuid.UUID = result.scalar_one()
        return run_id
