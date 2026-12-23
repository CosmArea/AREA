"""What a service package says of itself: what the clients show, and how a user connects it."""

from dataclasses import dataclass

from src.oauth.connection import ServiceConnection

__all__ = ["ServiceInfo"]


@dataclass(frozen=True)
class ServiceInfo:
    # The prefix of the service's node types: "github" for "github.issue_opened".
    slug: str
    name: str
    description: str
    # Drawn behind white text and icons: keep a contrast of at least 4.5:1 (WCAG AA).
    color: str
    # A Material Design Icons name (https://pictogrammers.com/library/mdi/), drawn by both clients.
    icon: str
    # None when there is nothing to connect.
    connection: ServiceConnection | None = None
