##
## EPITECH PROJECT, 2026
## CosmArea - workflows module
## File description:
## context class
##

from collections.abc import Callable, Mapping
from types import MappingProxyType
from typing import Any, Self

__all__ = ["ExecutionContext"]


type ContextCycler = Callable[[], None]


class ExecutionContext:
    """
    Class responsible for holding
    a workflow's execution context.

    The context includes the current
    input, as well as some
    """

    __slots__ = {"_variables", "_secrets", "_input", "_output"}

    def __init__(self) -> None:
        self._variables: dict[str, Any] = {}
        self._secrets: dict[str, Any] = {}
        self._input = None
        self._output = None

    @classmethod
    def create(cls, start_data: Any = None) -> tuple[Self, ContextCycler]:
        context = cls()

        context._input = start_data
        context._output = context._input

        return context, context._cycle

    @property
    def variables(self) -> Mapping[str, Any]:
        return MappingProxyType(self._variables)

    @property
    def secrets(self) -> Mapping[str, Any]:
        return MappingProxyType(self._secrets)

    @property
    def input(self) -> Any:
        return self._input

    @property
    def jsonata_data(self) -> dict[str, Any]:
        return {
            "input": self._input,
            "secrets": self._secrets,
            "variables": self._variables,
        }

    def set_output(self, output: Any) -> None:
        self._output = output

    def _cycle(self) -> None:
        """
        Note: Don't set the output to None;
        Not setting the output should be the
        same as passing the input back to the
        output.
        """
        self._input = self._output
