##
## EPITECH PROJECT, 2026
## CosmArea - workflows module
## File description:
## errors file
##


__all__ = ["ParseError"]


class ParseError(Exception):
    def __init__(self, base_err: Exception, *args) -> None:
        super().__init__(*args)
        self.base = base_err
