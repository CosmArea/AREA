"""The single consumer of the bot's updates: long polls getUpdates and dispatches each message.

The offset (last update_id + 1) is saved after each batch is handed to the listening workflows, so
a restart never replays a message. Delivery is at most once: messages still waiting in memory when
the server stops are lost. Only one worker may run per bot token: Telegram rejects concurrent
getUpdates calls (409).

"/start <token>" comes from a link that connects a chat to an AREA account (link.py). The worker
handles it itself: no workflow, run or log ever sees the token.
"""

import asyncio
import contextlib
import logging
from collections.abc import Awaitable, Callable
from typing import Any, Protocol

from sqlalchemy import text

from src.db.session import SessionLocal
from src.services.telegram.broker import Broker
from src.services.telegram.client import TelegramClient, TelegramError
from src.services.telegram.link import use_link

logger = logging.getLogger(__name__)

ERROR_BACKOFF = 5.0

# What the bot answers to a link: (linked, refused).
ANSWERS = {
    "en": (
        "Telegram is connected to your AREA account.",
        "This link has expired or was already used. Start again from the Services page of AREA.",
    ),
    "fr": (
        "Telegram est connecté à ton compte AREA.",
        "Ce lien a expiré ou a déjà servi. Recommence depuis la page Services d'AREA.",
    ),
}


def link_token(message: dict[str, Any]) -> str | None:
    """The token of a "/start <token>" message, or None for any other message."""
    command, _, token = (message.get("text") or "").partition(" ")
    return token.strip() or None if command.split("@", 1)[0] == "/start" else None


class OffsetStore(Protocol):
    async def load(self) -> int | None: ...

    async def save(self, offset: int) -> None: ...


class PostgresOffsetStore:
    """The offset lives in the one-row telegram_state table (003_telegram.sql)."""

    async def load(self) -> int | None:
        async with SessionLocal() as session:
            result = await session.execute(text("SELECT update_offset FROM telegram_state"))
            row = result.first()
        return None if row is None else int(row[0])

    async def save(self, offset: int) -> None:
        async with SessionLocal() as session:
            await session.execute(
                text(
                    "INSERT INTO telegram_state (id, update_offset) VALUES (1, :offset) "
                    "ON CONFLICT (id) DO UPDATE SET update_offset = EXCLUDED.update_offset"
                ),
                {"offset": offset},
            )
            await session.commit()


class TelegramPoller:
    def __init__(
        self,
        client: TelegramClient,
        broker: Broker,
        store: OffsetStore,
        poll_timeout: int = 30,
        link: Callable[[str, int], Awaitable[bool]] = use_link,
    ) -> None:
        self._client = client
        self._broker = broker
        self._store = store
        self._poll_timeout = poll_timeout
        self._link = link
        self._task: asyncio.Task[None] | None = None

    async def run_once(self) -> int:
        """Fetches one batch of updates and dispatches it. Returns the number of updates."""
        offset = await self._store.load()
        updates = await asyncio.to_thread(self._client.get_updates, offset, self._poll_timeout)
        if not updates:
            return 0

        for update in updates:
            message = update.get("message")
            if message is None:
                continue
            if (token := link_token(message)) is not None:
                await self._link_chat(message, token)
            elif not self._broker.publish(message):
                # Never log the text: only identifiers.
                logger.info(
                    "Telegram update %s from unlinked chat %s ignored",
                    update["update_id"],
                    message["chat"]["id"],
                )

        await self._store.save(max(u["update_id"] for u in updates) + 1)
        return len(updates)

    async def _link_chat(self, message: dict[str, Any], token: str) -> None:
        chat = message["chat"]
        if chat["type"] != "private":
            return  # in a group, every member's messages would reach the user's workflows
        linked = await self._link(token, chat["id"])
        language = str(message.get("from", {}).get("language_code", ""))
        answers = ANSWERS["fr" if language.startswith("fr") else "en"]
        try:
            await asyncio.to_thread(
                self._client.send_message, chat["id"], answers[0 if linked else 1]
            )
        except TelegramError as err:
            # The chat is linked anyway, and the clients show it.
            logger.warning("no answer sent to a Telegram link: %s", err)

    async def run(self) -> None:
        while True:
            try:
                await self.run_once()
            except asyncio.CancelledError:
                raise
            except TelegramError as err:
                logger.warning("%s, retrying in %s s", err, ERROR_BACKOFF)
                await asyncio.sleep(ERROR_BACKOFF)
            except Exception:
                logger.exception("Telegram poller failed, retrying in %s s", ERROR_BACKOFF)
                await asyncio.sleep(ERROR_BACKOFF)

    def start(self) -> None:
        self._task = asyncio.create_task(self.run(), name="telegram-poller")

    async def stop(self) -> None:
        if self._task is None:
            return
        self._task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await self._task
        self._task = None
        self._client.close()
