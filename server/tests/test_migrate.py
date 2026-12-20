import uuid
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.pool import NullPool

from src.db.migrate import MIGRATIONS, apply_migrations
from src.db.session import engine as main_engine

pytestmark = pytest.mark.anyio


@pytest.fixture
async def empty_db() -> AsyncIterator[AsyncEngine]:
    """A new, empty database, dropped at the end of the test."""
    name = f"test_migrate_{uuid.uuid4().hex}"
    # NullPool: each test runs in its own event loop, so no connection is kept between tests.
    options = {"poolclass": NullPool, "connect_args": {"ssl": "disable"}}
    admin = create_async_engine(main_engine.url, isolation_level="AUTOCOMMIT", **options)
    engine = create_async_engine(main_engine.url.set(database=name), **options)
    async with admin.connect() as conn:
        await conn.execute(text(f'CREATE DATABASE "{name}"'))
    try:
        yield engine
    finally:
        await engine.dispose()
        async with admin.connect() as conn:
            await conn.execute(text(f'DROP DATABASE "{name}"'))
        await admin.dispose()


async def test_migrations_apply_once_then_nothing(empty_db: AsyncEngine) -> None:
    async with empty_db.begin() as conn:
        first = await apply_migrations(conn)
    async with empty_db.begin() as conn:
        second = await apply_migrations(conn)
        tables = await conn.execute(
            text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
        )

    assert first == [path.name for path in sorted(MIGRATIONS.glob("*.sql"))]
    assert second == []
    expected = {"users", "services", "subscriptions", "workflows", "runs", "handled_events"}
    assert expected <= {row[0] for row in tables}


async def test_migration_with_semicolons_inside_statements(
    empty_db: AsyncEngine, tmp_path: Path
) -> None:
    (tmp_path / "001_tricky.sql").write_text(
        "CREATE TABLE notes (body TEXT NOT NULL DEFAULT 'a;b');\n"
        "CREATE FUNCTION answer() RETURNS INT AS $$\n"
        "BEGIN\n  RETURN 42;\nEND;\n$$ LANGUAGE plpgsql;\n"
    )

    async with empty_db.begin() as conn:
        applied = await apply_migrations(conn, tmp_path)
        await conn.execute(text("INSERT INTO notes DEFAULT VALUES"))
        body = (await conn.execute(text("SELECT body FROM notes"))).scalar_one()
        answer = (await conn.execute(text("SELECT answer()"))).scalar_one()

    assert applied == ["001_tricky.sql"]
    assert body == "a;b"
    assert answer == 42


async def test_failed_migration_is_rolled_back(empty_db: AsyncEngine, tmp_path: Path) -> None:
    (tmp_path / "001_broken.sql").write_text("CREATE TABLE ok (id INT);\nNOT VALID SQL;\n")

    with pytest.raises(Exception):  # noqa: B017 (any database error)
        async with empty_db.begin() as conn:
            await apply_migrations(conn, tmp_path)

    async with empty_db.connect() as conn:
        tables = await conn.execute(
            text("SELECT to_regclass('ok'), to_regclass('schema_migrations')")
        )
        assert tables.one() == (None, None)
