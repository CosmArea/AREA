"""Response bodies shared by the routes, so the OpenAPI description has a schema for each."""

from typing import Any

from pydantic import BaseModel


class Message(BaseModel):
    """A short human-readable message. Errors raised with HTTPException have this shape too."""

    detail: str


def error(description: str) -> dict[str, Any]:
    """One documented error response, for a route's `responses`."""
    return {"model": Message, "description": description}
