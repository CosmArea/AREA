"""The server's own INFO messages reach the console; third-party loggers keep their level."""

import logging
from collections.abc import Iterator

import pytest

from src import logs


@pytest.fixture(autouse=True)
def clean_src_logger() -> Iterator[None]:
    logger = logging.getLogger("src")
    handlers, level = list(logger.handlers), logger.level
    # Importing the app already configured the logger, writing to the real stderr.
    logger.handlers[:] = []
    yield
    logger.handlers[:], logger.level = handlers, level


def test_info_messages_of_the_server_are_printed(capsys: pytest.CaptureFixture[str]) -> None:
    logs.configure()

    logging.getLogger("src.services.telegram.worker").info("update 1 from unlinked chat 42 ignored")

    assert "INFO:     src.services.telegram.worker: update 1 from unlinked chat 42 ignored" in (
        capsys.readouterr().err
    )


def test_third_party_loggers_are_left_alone(capsys: pytest.CaptureFixture[str]) -> None:
    logs.configure()

    logging.getLogger("httpx").info("HTTP Request: GET https://api.telegram.org/bot<token>/getMe")

    assert "api.telegram.org" not in capsys.readouterr().err


def test_log_level_is_read_from_the_environment(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("LOG_LEVEL", "warning")
    logs.configure()

    logging.getLogger("src.runner.loop").info("runner started")
    logging.getLogger("src.runner.loop").warning("polling failed")

    err = capsys.readouterr().err
    assert "runner started" not in err
    assert "polling failed" in err


def test_configuring_twice_prints_each_message_once(capsys: pytest.CaptureFixture[str]) -> None:
    logs.configure()
    logs.configure()

    logging.getLogger("src").info("once")

    assert capsys.readouterr().err.count("once") == 1


def test_an_unknown_level_stops_the_server_with_a_clear_message(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOG_LEVEL", "verbose")

    with pytest.raises(ValueError, match="LOG_LEVEL=VERBOSE is not a log level"):
        logs.configure()
