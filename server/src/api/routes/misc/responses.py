##
## EPITECH PROJECT, 2026
## CosmArea - api.routes.misc module
## File description:
## responses file
##

from pydantic import BaseModel


__all__ = ["HealthResponse", "AboutResponse"]


class HealthResponse(BaseModel):
    status: str

class AboutResponse(BaseModel):
    events: list[AboutResponseEvent]
    reactions: list[AboutResponseReaction]

class AboutResponseEvent(BaseModel):
    name: str

class AboutResponseReaction(BaseModel):
    name: str
