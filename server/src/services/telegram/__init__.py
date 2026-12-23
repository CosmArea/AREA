"""Telegram service: a bot (token, not OAuth2) with one action and one REAction.

`load` registers both node types; the server calls it with every other service package.
"""

import asyncio
import logging
from typing import Any

from src.services.info import ServiceInfo
from src.services.telegram.broker import broker
from src.services.telegram.client import client_from_env
from src.services.telegram.connection import TelegramConnection
from src.services.telegram.event import MessageReceived
from src.services.telegram.reaction import SendMessage
from src.services.telegram.worker import PostgresOffsetStore, TelegramPoller
from src.workflows.event import WorkflowEvent
from src.workflows.reaction import WorkflowReaction

__all__ = ["INFO", "EVENT_TYPE", "REACTION_TYPE", "load", "start_poller"]

EVENT_TYPE = "telegram.message_received"
REACTION_TYPE = "telegram.send_message"

logger = logging.getLogger(__name__)


INFO = ServiceInfo(
    slug="telegram",
    name="Telegram",
    description="Talk with the AREA bot in a Telegram chat.",
    color="#1B6FA0",
    icon="send",
    connection=TelegramConnection("telegram"),
)


def load(
    workflow_events: dict[str, type[WorkflowEvent[Any]]],
    workflow_reactions: dict[str, type[WorkflowReaction[Any]]],
) -> None:
    workflow_events[EVENT_TYPE] = MessageReceived
    workflow_reactions[REACTION_TYPE] = SendMessage


def start_poller() -> TelegramPoller | None:
    """Starts the update polling worker in the running event loop, if a bot token is set."""
    client = client_from_env()
    if client is None:
        logger.info("TELEGRAM_BOT_TOKEN is not set: Telegram is off")
        return None
    asyncio.get_running_loop()  # fails early outside an event loop
    poller = TelegramPoller(client, broker, PostgresOffsetStore())
    poller.start()
    return poller
