##
## EPITECH PROJECT, 2026
## CosmArea - workflows module
## File description:
## context class
##

from typing import Any, Mapping, Self, Callable
from types import MappingProxyType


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
        self._variables = {}
        self._secrets = {}
        self._input = None
        self._output = None

    @classmethod
    def create(cls) -> tuple[Self, ContextCycler]:
        context = cls()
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

    def set_output(self, output: Any) -> None:
        self._output = output

    def _cycle(self) -> None:
        self._input = self._output
        self._output = None
