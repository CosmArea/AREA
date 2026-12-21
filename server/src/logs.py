"""Logging of the server's own modules (the "src" loggers).

Uvicorn configures only its own loggers, so without this the INFO messages of the server (the
runner starting, Telegram turned off, a message from an unknown chat...) were dropped, and only
warnings reached the console. Third-party loggers such as httpx keep their own level: their URLs
can hold a bot token.
"""

import logging
import os

DEFAULT_LEVEL = "INFO"
FORMAT = "%(levelprefix)s %(name)s: %(message)s"

# Marks the handler added here, so that configuring twice does not print every line twice.
_HANDLER_NAME = "area-server"


class UvicornLikeFormatter(logging.Formatter):
    """Starts each line like Uvicorn's own ("INFO:     ..."), so the console reads as one log."""

    def format(self, record: logging.LogRecord) -> str:
        record.levelprefix = f"{record.levelname}:".ljust(9)
        return super().format(record)


def configure() -> None:
    """Prints the "src" messages at LOG_LEVEL (INFO by default) and above on stderr."""
    name = os.getenv("LOG_LEVEL", DEFAULT_LEVEL).strip().upper() or DEFAULT_LEVEL
    level = logging.getLevelNamesMapping().get(name)
    if level is None:
        raise ValueError(f"LOG_LEVEL={name} is not a log level: use DEBUG, INFO, WARNING or ERROR")

    logger = logging.getLogger("src")
    logger.setLevel(level)
    if not any(handler.get_name() == _HANDLER_NAME for handler in logger.handlers):
        handler = logging.StreamHandler()
        handler.set_name(_HANDLER_NAME)
        handler.setFormatter(UvicornLikeFormatter(FORMAT))
        logger.addHandler(handler)
