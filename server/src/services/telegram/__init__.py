"""Telegram service: a bot (token, not OAuth2) with one action and one REAction.

Importing this package registers both node types in the workflow engine.
"""

import asyncio
import logging

from src.services.telegram.broker import broker
from src.services.telegram.client import client_from_env
from src.services.telegram.event import MessageReceived
from src.services.telegram.reaction import SendMessage
from src.services.telegram.worker import PostgresOffsetStore, TelegramPoller
from src.workflows.event import WORKFLOW_EVENTS
from src.workflows.reaction import WORKFLOW_REACTIONS

__all__ = ["EVENT_TYPE", "REACTION_TYPE", "start_poller"]

EVENT_TYPE = "telegram-message-received"
REACTION_TYPE = "telegram-send-message"

WORKFLOW_EVENTS[EVENT_TYPE] = MessageReceived()
WORKFLOW_REACTIONS[REACTION_TYPE] = SendMessage()

logger = logging.getLogger(__name__)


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
