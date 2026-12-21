"""What the clients show of a service package, served by GET /about.json."""

from dataclasses import dataclass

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
