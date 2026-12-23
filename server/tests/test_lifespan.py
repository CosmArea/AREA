"""What starts with the server, and in which order."""

import asyncio

import pytest

from src import runner
from src.api.main import app
from src.oauth import refresh
from src.services import telegram

pytestmark = pytest.mark.anyio


class FakeRunner:
    def __init__(self, steps: list[str]) -> None:
        self.steps = steps

    async def recover(self) -> None:
        self.steps.append("interrupted runs closed")

    async def sync(self) -> None:
        self.steps.append("workflows loaded")

    async def forever(self) -> None:
        pass

    async def drain(self) -> None:
        self.steps.append("runs drained")


@pytest.fixture
def steps(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Records the steps of the server's life, without a database nor a Telegram token."""
    steps: list[str] = []
    monkeypatch.setattr(runner, "from_env", lambda: FakeRunner(steps))
    monkeypatch.setattr(telegram, "start_poller", lambda: steps.append("telegram polled"))

    async def refresh_forever() -> None:
        steps.append("tokens refreshed")
        await asyncio.Event().wait()

    monkeypatch.setattr(refresh, "forever", refresh_forever)
    return steps


async def test_the_workflows_listen_before_telegram_is_polled(steps: list[str]) -> None:
    async with app.router.lifespan_context(app):
        assert steps == ["interrupted runs closed", "workflows loaded", "telegram polled"]
    assert steps[-1] == "runs drained"


async def test_telegram_is_not_polled_without_a_runner(
    steps: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(runner, "from_env", lambda: None)
    async with app.router.lifespan_context(app):
        pass
    assert steps == []


async def test_tokens_are_refreshed_while_the_runner_works(steps: list[str]) -> None:
    async with app.router.lifespan_context(app):
        await asyncio.sleep(0)
        assert "tokens refreshed" in steps
