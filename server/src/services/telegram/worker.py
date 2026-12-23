"""The single consumer of the bot's updates: long polls getUpdates and dispatches each message.

The offset (last update_id + 1) is saved after each batch is handed to the listening workflows, so
a restart never replays a message. Delivery is at most once: messages still waiting in memory when
the server stops are lost. Only one worker may run per bot token: Telegram rejects concurrent
getUpdates calls (409).

"/start <token>" comes from a link that connects a chat to an AREA account (link.py). The worker
handles it itself: no workflow, run or log ever sees the token. It also handles "/disconnect".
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
from src.services.telegram.link import disconnect_chat, use_link

logger = logging.getLogger(__name__)

ERROR_BACKOFF = 5.0

# What the bot answers: (linked, link refused, disconnected). The first names the account, so
# someone tricked into opening another person's link can tell.
ANSWERS = {
    "en": (
        "This chat is now connected to the AREA account {account}. Its workflows can read what you "
        "write here and send you messages.\n\nNot your account? Send /disconnect.",
        "This link has expired or was already used. Start again from the Services page of AREA.",
        "This chat is no longer connected to any AREA account.",
    ),
    "fr": (
        "Ce chat est maintenant connecté au compte AREA {account}. Ses workflows peuvent lire ce "
        "que tu écris ici et t'envoyer des messages.\n\nCe n'est pas ton compte ? Envoie "
        "/disconnect.",
        "Ce lien a expiré ou a déjà servi. Recommence depuis la page Services d'AREA.",
        "Ce chat n'est plus connecté à aucun compte AREA.",
    ),
}


def command(message: dict[str, Any]) -> tuple[str, str]:
    """The first word of a message, without the bot's name, and the rest."""
    word, _, rest = (message.get("text") or "").partition(" ")
    return word.split("@", 1)[0], rest.strip()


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
        link: Callable[[str, int], Awaitable[str | None]] = use_link,
        disconnect: Callable[[int], Awaitable[None]] = disconnect_chat,
    ) -> None:
        self._client = client
        self._broker = broker
        self._store = store
        self._poll_timeout = poll_timeout
        self._link = link
        self._disconnect = disconnect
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
            name, token = command(message)
            if name == "/disconnect" or (name == "/start" and token):
                await self._change_link(message, token if name == "/start" else None)
            elif not self._broker.publish(message):
                # Never log the text: only identifiers.
                logger.info(
                    "Telegram update %s from unlinked chat %s ignored",
                    update["update_id"],
                    message["chat"]["id"],
                )

        await self._store.save(max(u["update_id"] for u in updates) + 1)
        return len(updates)

    async def _change_link(self, message: dict[str, Any], token: str | None) -> None:
        """Links the chat with the token, or disconnects it without one, and answers."""
        chat = message["chat"]
        if chat["type"] != "private":
            return  # in a group, every member's messages would reach the user's workflows
        language = str(message.get("from", {}).get("language_code", ""))
        linked, refused, disconnected = ANSWERS["fr" if language.startswith("fr") else "en"]
        if token is None:
            await self._disconnect(chat["id"])
            answer = disconnected
        else:
            account = await self._link(token, chat["id"])
            answer = linked.format(account=account) if account else refused
        try:
            await asyncio.to_thread(self._client.send_message, chat["id"], answer)
        except TelegramError as err:
            # The change is made anyway, and the clients show it.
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
