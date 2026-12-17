##
## EPITECH PROJECT, 2026
## CosmArea - services.builtin module
## File description:
## reactions file
##

from typing import Any

from src.workflows.reaction import *

__all__ = ["LogsNewMessageReaction"]


class LogsNewMessageReaction(WorkflowReaction):
    def execute(self, data: Any | None) -> Any | None:
        print(data)
        return data
