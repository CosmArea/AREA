##
## EPITECH PROJECT, 2026
## CosmArea - services.timer module
## File description:
## Current time, in one place so tests can replace it
##

from datetime import UTC, datetime

__all__ = ["now"]


def now() -> datetime:
    return datetime.now(UTC)
