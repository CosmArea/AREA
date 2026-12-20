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
    name = "Write to the server log"
    description = "Prints its input in the server log, to check what a workflow carries."

    def execute(self, data: Any | None) -> Any | None:
        print(data)
        return data
