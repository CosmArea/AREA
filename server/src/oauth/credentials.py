"""The service tokens of the user who owns the workflow being polled or run.

The runner sets them around each workflow's poll and run. asyncio copies them into the task and
the thread the workflow runs in, so a service reads the token of that workflow's owner, and of
no one else.
"""

from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from types import MappingProxyType

__all__ = ["NotConnectedError", "TokenRefusedError", "owner_tokens", "token"]

_tokens: ContextVar[Mapping[str, str]] = ContextVar("service_tokens", default=MappingProxyType({}))


class NotConnectedError(RuntimeError):
    """The owner of the workflow did not connect the service it uses."""


class TokenRefusedError(RuntimeError):
    """
    The service refused the owner's token (a 401: access revoked). The runner then marks the
    connection as to be made again. The message never holds the token.
    """

    def __init__(self, service: str, message: str) -> None:
        super().__init__(message)
        self.service = service


def token(service: str, name: str) -> str:
    """The owner's access token for this service (its slug), or NotConnectedError."""
    value = _tokens.get().get(service)
    if value is None:
        raise NotConnectedError(f"{name} is not connected to the workflow owner's account")
    return value


@contextmanager
def owner_tokens(tokens: Mapping[str, str]) -> Iterator[None]:
    """Makes these tokens the ones services see, until the block ends."""
    reset = _tokens.set(MappingProxyType(dict(tokens)))
    try:
        yield
    finally:
        _tokens.reset(reset)
