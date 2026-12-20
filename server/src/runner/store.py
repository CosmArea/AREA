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
            text("SELECT id, user_id, updated_at, definition FROM workflows WHERE enabled")
        )
        return list(result)


async def service_tokens() -> dict[uuid.UUID, dict[str, str]]:
    """The access token of every connected service, by user and by service slug."""
    async with SessionLocal() as session:
        result = await session.execute(
            text(
                "SELECT sub.user_id, s.slug, sub.access_token FROM subscriptions sub "
                "JOIN services s ON s.id = sub.service_id WHERE sub.access_token IS NOT NULL"
            )
        )
        tokens: dict[uuid.UUID, dict[str, str]] = {}
        for user_id, slug, access_token in result:
            tokens.setdefault(user_id, {})[slug] = access_token
        return tokens


async def start_run(workflow_id: uuid.UUID) -> uuid.UUID:
    async with SessionLocal() as session:
        result = await session.execute(
            text("INSERT INTO runs (workflow_id, status) VALUES (:id, 'running') RETURNING id"),
            {"id": workflow_id},
        )
        await session.commit()
        run_id: uuid.UUID = result.scalar_one()
        return run_id


async def fail_interrupted_runs() -> int:
    """Closes the runs a previous server left open when it was killed. Returns their number."""
    async with SessionLocal() as session:
        result = await session.execute(
            text(
                "UPDATE runs SET status = 'failed', finished_at = now(), "
                "error = 'interrupted: the server stopped during the run' "
                "WHERE status = 'running' RETURNING id"
            )
        )
        await session.commit()
        return len(result.all())


async def finish_run(
    run_id: uuid.UUID,
    status: Literal["success", "failed"],
    payload: Any = None,
    error: str | None = None,
) -> None:
    """Closes a run. The payload is stored as JSON, values JSON cannot hold become strings."""
    stored = json.loads(json.dumps(payload, default=str))
    async with SessionLocal() as session:
        await session.execute(
            text(
                "UPDATE runs SET status = :status, payload = :payload, error = :error, "
                "finished_at = now() WHERE id = :id"
            ).bindparams(bindparam("payload", type_=JSONB(none_as_null=True))),
            {"id": run_id, "status": status, "payload": stored, "error": error},
        )
        await session.commit()
