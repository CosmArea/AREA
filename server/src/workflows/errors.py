##
## EPITECH PROJECT, 2026
## CosmArea - workflows module
## File description:
## errors file
##

from typing import Any

__all__ = ["ParseError", "WorkflowValidationError"]


class ParseError(Exception):
    def __init__(self, base_err: Exception, *args: Any) -> None:
        super().__init__(*args)
        self.base = base_err

    def __str__(self) -> str:
        return f"{super().__str__()}: {self.base}"


class WorkflowValidationError(ValueError):
    """A workflow that parses but breaks a structural rule."""
