##
## EPITECH PROJECT, 2026
## CosmArea - workflows module
## File description:
## errors file
##

from typing import Any

__all__ = ["ParseError"]


class ParseError(Exception):
    def __init__(self, base_err: Exception, *args: Any) -> None:
        super().__init__(*args)
        self.base = base_err
