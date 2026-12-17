import asyncio
import uuid
from collections.abc import AsyncIterator

import pytest
from sqlalchemy import text

from src.db import session
from src.db.migrate import apply_migrations
from src.hooks.dedup import claim_events, hash_event_key, purge_handled_events

pytestmark = pytest.mark.anyio


@pytest.fixture
async def workflow_id() -> AsyncIterator[uuid.UUID]:
    """Applique les migrations et crée un workflow, sans événement traité."""
    async with session.engine.begin() as conn:
        await apply_migrations(conn)
        await conn.execute(text("TRUNCATE users CASCADE"))
        await conn.execute(
            text("INSERT INTO services (slug, name) VALUES ('test', 'Test') ON CONFLICT DO NOTHING")
        )
        user_id = await conn.scalar(
            text("INSERT INTO users (email, password_hash) VALUES ('a@b.c', 'x') RETURNING id")
        )
        new_id = await conn.scalar(
            text(
                "INSERT INTO workflows (user_id, name, action_service_id, action_type, "
                "reaction_service_id, reaction_type) "
                "SELECT :user_id, 'test', id, 'event', id, 'react' FROM services "
                "WHERE slug = 'test' RETURNING id"
            ),
            {"user_id": user_id},
        )
    yield new_id
    # Chaque test a sa propre boucle : on vide le pool de connexions.
    await session.engine.dispose()


async def poll(workflow_id: uuid.UUID, keys: list[str]) -> list[str]:
    """Un poll du hook, dans sa propre session, comme un worker."""
    async with session.SessionLocal() as db:
        return await claim_events(db, workflow_id, keys)


async def test_first_poll_records_old_events_without_starting(workflow_id: uuid.UUID) -> None:
    assert await poll(workflow_id, ["old-1", "old-2"]) == []

    # Le poll suivant revoit les anciens + un nouveau : seul le nouveau est lancé.
    assert await poll(workflow_id, ["old-1", "old-2", "new-1"]) == ["new-1"]


async def test_same_poll_twice_starts_nothing_again(workflow_id: uuid.UUID) -> None:
    await poll(workflow_id, [])
    assert await poll(workflow_id, ["a", "b"]) == ["a", "b"]

    # Redémarrage : seul ce qui est en base est gardé.
    await session.engine.dispose()

    assert await poll(workflow_id, ["a", "b"]) == []


async def test_two_polls_at_the_same_time_start_each_event_once(workflow_id: uuid.UUID) -> None:
    await poll(workflow_id, [])

    first, second = await asyncio.gather(
        poll(workflow_id, ["a", "b", "c"]), poll(workflow_id, ["b", "c", "d"])
    )

    started = first + second
    assert sorted(started) == ["a", "b", "c", "d"]


async def test_duplicate_in_one_poll_starts_once(workflow_id: uuid.UUID) -> None:
    await poll(workflow_id, [])

    assert await poll(workflow_id, ["a", "a", "b"]) == ["a", "b"]


async def test_deleted_workflow_starts_nothing() -> None:
    async with session.engine.begin() as conn:
        await apply_migrations(conn)

    assert await poll(uuid.uuid4(), ["a"]) == []
    await session.engine.dispose()


async def test_purge_deletes_only_old_events(workflow_id: uuid.UUID) -> None:
    await poll(workflow_id, ["recent"])
    async with session.engine.begin() as conn:
        await conn.execute(
            text(
                "INSERT INTO handled_events (workflow_id, event_key, handled_at) "
                "VALUES (:id, 'old', now() - INTERVAL '31 days')"
            ),
            {"id": workflow_id},
        )

    async with session.SessionLocal() as db:
        assert await purge_handled_events(db) == 1

    async with session.engine.connect() as conn:
        keys = await conn.scalars(text("SELECT event_key FROM handled_events"))
        assert list(keys) == ["recent"]


def test_hash_key_ignores_field_order() -> None:
    assert hash_event_key({"chat": 1, "text": "hi"}) == hash_event_key({"text": "hi", "chat": 1})
    assert hash_event_key({"chat": 1, "text": "hi"}) != hash_event_key({"chat": 2, "text": "hi"})
