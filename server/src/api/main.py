import asyncio
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src import logs, runner, services
from src.api.routes import about, auth, connections, health, mobile, runs, workflows
from src.db import session
from src.oauth import refresh
from src.services import telegram

logs.configure()

FRONTEND_URL = os.getenv("FRONTEND_URL")

# The engine checks event and reaction types against these registries when a workflow is saved.
services.load_all()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    background = runner.from_env()
    if background is not None:
        await background.recover()
        # The workflows listen first: Telegram hands over the messages that were waiting at once.
        await background.sync()
    task = asyncio.create_task(background.forever()) if background else None
    # Only the runner uses the tokens while nobody is connected: it runs along with it.
    refresher = asyncio.create_task(refresh.forever()) if background else None
    # Without a runner nothing listens, so polling would consume the messages and drop them.
    poller = telegram.start_poller() if background else None
    yield
    if poller is not None:
        await poller.stop()
    if refresher is not None:
        refresher.cancel()
        with suppress(asyncio.CancelledError):
            await refresher
    if task is not None and background is not None:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
        await background.drain()
    await session.engine.dispose()


app = FastAPI(
    title="AREA",
    version="0.1.0",
    description="AREA application server. The web and mobile clients call only these endpoints.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL] if FRONTEND_URL else [],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(workflows.router)
app.include_router(runs.router)
app.include_router(connections.router)
app.include_router(connections.login_router)
app.include_router(about.router)
app.include_router(mobile.router)
