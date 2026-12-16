##
## EPITECH PROJECT, 2026
## CosmArea - services.builtin module
## File description:
## reactions file
##

from typing import Any

from src.workflows.reaction import *

__all__ = ["LogsNewMessageReaction"]


class LogsNewMessageReaction(WorkflowReaction[None]):
    def __init__(self) -> None:
        pass

    def execute(self, data: Any | None) -> Any | None:
        print(data)
        return None

    def set_config(self, config: None) -> None:
        return

    @classmethod
    def config_type(cls):
        return None
