"""Shared test setup.

The tests run against a real PostgreSQL, configured by the same PG_* variables as the server.
Locally, start the database with `docker compose up -d postgres` and export the variables of
your .env (PG_HOST=localhost). In CI, a postgres service container provides it.
"""

from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient, Response

from src.api.main import app
from src.db import session
from tests.openapi_check import check_response


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    async def conforms(response: Response) -> None:
        await response.aread()
        check_response(response)

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        event_hooks={"response": [conforms]},
    ) as client:
        yield client
    # Each test runs in its own event loop: do not keep its connections in the pool.
    await session.engine.dispose()
