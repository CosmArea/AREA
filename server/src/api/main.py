import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src import services
from src.api.routes import auth, health, workflows
from src.db import session
from src.services import telegram

FRONTEND_URL = os.getenv("FRONTEND_URL")

# The engine checks event and reaction types against these registries when a workflow is saved.
services.load_all()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    poller = telegram.start_poller()
    yield
    if poller is not None:
        await poller.stop()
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
