"""Small client for the Riot Games API, shared by the League of Legends actions.

Every request carries the API key in the X-Riot-Token header. This module never logs a
URL, and its errors never hold the key, a Riot ID or a puuid (personal data).
"""

import logging
import os
import threading
import time
from collections.abc import Callable
from typing import Any

import httpx

TIMEOUT_SECONDS = 10
# A generic name: no personal data in it, like the GitHub client.
USER_AGENT = "AREA-server"

# httpx logs every request URL at INFO level, and ours must stay out of the logs.
logging.getLogger("httpx").setLevel(logging.WARNING)

# Closed routing lists of the official documentation (developer.riotgames.com, routing
# values). A routing value builds the request host name, so any other value is refused.
# They are public so the clients can offer them as pre-filled choices and the future
# action configs can declare them as a Literal.
# shortcut: ph2 and th2 are still listed by the docs but have no DNS record (verified),
# so they are left out; re-add them if Riot restores their hosts.
PLATFORMS = frozenset(
    {
        "br1",
        "eun1",
        "euw1",
        "jp1",
        "kr",
        "la1",
        "la2",
        "me1",
        "na1",
        "oc1",
        "ru",
        "sg2",
        "tr1",
        "tw2",
        "vn2",
    }
)
REGIONS = frozenset({"americas", "asia", "europe", "sea"})

# The regional routing value of each platform, for the endpoints that route by region
# (MATCH-V5). Public, so a client can derive the region of a chosen platform.
# ACCOUNT-V1 is the exception: it refuses "sea" (verified: 403) and returns the same data
# on "americas", "asia" and "europe", so a Riot ID lookup can use any of those three.
PLATFORM_REGIONS = {
    "br1": "americas",
    "la1": "americas",
    "la2": "americas",
    "na1": "americas",
    "jp1": "asia",
    "kr": "asia",
    "eun1": "europe",
    "euw1": "europe",
    "me1": "europe",
    "ru": "europe",
    "tr1": "europe",
    "oc1": "sea",
    "sg2": "sea",
    "tw2": "sea",
    "vn2": "sea",
}

# The runner waits for each poll before the next workflow: sleeping through a long
# Retry-After would block everyone's workflows. A short one is waited out and retried;
# a longer one memorizes the deadline, and every call before it fails at once, without
# contacting the API.
SHORT_RETRY_SECONDS = 2
MAX_RETRIES = 3
# Riot documents Retry-After in seconds on a 429; this is the fallback when it is absent.
DEFAULT_RETRY_AFTER_SECONDS = 60


class RiotError(Exception):
    """A Riot API call failed. The message never holds the key, a Riot ID or a puuid."""


class RiotKeyRefused(RiotError):  # noqa: N818 (named after the Riot error)
    """401 or 403: the API key is invalid or expired (development keys last 24 hours)."""


class RiotRateLimited(RiotError):  # noqa: N818
    """429: the rate limit is reached. No request is sent before the retry deadline."""


class RiotNotFound(RiotError):  # noqa: N818
    """404: the Riot ID, puuid or match does not exist."""


class RiotClient:
    """Calls the Riot API with one key, on the platform or the regional routing hosts."""

    def __init__(
        self,
        api_key: str,
        http: httpx.Client | None = None,
        sleep: Callable[[float], None] = time.sleep,
        now: Callable[[], float] = time.monotonic,
    ) -> None:
        self._key = api_key
        self._http = http if http is not None else httpx.Client(timeout=TIMEOUT_SECONDS)
        self._sleep = sleep
        self._now = now
        # The client is shared between threads: the cooldown state is guarded by this lock.
        self._lock = threading.Lock()
        self._retry_at = 0.0

    def get_platform(self, platform: str, path: str) -> Any:
        """GET https://<platform>.api.riotgames.com<path> and return the decoded body."""
        if platform not in PLATFORMS:
            choices = ", ".join(sorted(PLATFORMS))
            raise RiotError(f"unknown Riot platform, expected one of: {choices}")
        return self._get(platform, path)

    def get_regional(self, region: str, path: str) -> Any:
        """GET https://<region>.api.riotgames.com<path> and return the decoded body."""
        if region not in REGIONS:
            choices = ", ".join(sorted(REGIONS))
            raise RiotError(f"unknown Riot region, expected one of: {choices}")
        return self._get(region, path)

    def _get(self, routing: str, path: str) -> Any:
        # The path is built by the service code, which URL-quotes the user data in it.
        # It is never echoed in an error: it can hold a Riot ID or a puuid.
        # Only a real ".." segment is refused: URL-quoting keeps dots, so a Riot ID such
        # as "a..b" stays valid.
        if not path.startswith("/") or any(seg == ".." for seg in path.split("/")):
            raise RiotError("invalid Riot API path")
        retries = 0
        while True:
            with self._lock:
                if self._retry_at > self._now():
                    raise RiotRateLimited("Riot rate limit reached, retry later")
            try:
                response = self._http.get(
                    f"https://{routing}.api.riotgames.com{path}",
                    headers={"X-Riot-Token": self._key, "User-Agent": USER_AGENT},
                )
            except httpx.InvalidURL:
                # Not an HTTPError: an unquoted control character is a caller bug, and it
                # must not escape RiotError.
                raise RiotError("invalid Riot API path") from None
            except httpx.HTTPError as err:
                # The httpx error message holds the URL, so only keep its type.
                raise RiotError(f"Riot did not answer: {type(err).__name__}") from None
            if response.status_code != 429:
                return self._read(response)
            retry_after = _retry_after(response)
            if retry_after <= SHORT_RETRY_SECONDS and retries < MAX_RETRIES:
                retries += 1
                self._sleep(retry_after)
                continue
            with self._lock:
                # Never shorten a cooldown another thread has already set.
                self._retry_at = max(self._retry_at, self._now() + retry_after)
            raise RiotRateLimited(f"Riot rate limit reached, retry in {retry_after} seconds")

    @staticmethod
    def _read(response: httpx.Response) -> Any:
        if response.status_code in (401, 403):
            raise RiotKeyRefused(
                "Riot refused the API key: it is invalid or expired"
                " (development keys last 24 hours)"
            )
        if response.status_code == 404:
            raise RiotNotFound("Riot did not find this")
        if response.status_code != 200:
            raise RiotError(f"Riot answered {response.status_code}")
        try:
            return response.json()
        except ValueError:
            raise RiotError("Riot sent an unexpected answer") from None


def _retry_after(response: httpx.Response) -> int:
    """The Retry-After of a 429, in seconds (Riot sends an integer), else the default."""
    try:
        return max(0, int(response.headers.get("Retry-After", "")))
    except ValueError:
        return DEFAULT_RETRY_AFTER_SECONDS


def client_from_env() -> RiotClient | None:
    """The client for RIOT_API_KEY, or None when it is not set (the service is then off)."""
    key = os.getenv("RIOT_API_KEY", "").strip()
    return RiotClient(key) if key else None


_shared: RiotClient | None = None
_shared_lock = threading.Lock()


def shared_client() -> RiotClient | None:
    """The process-wide client, so the rate-limit cooldown is shared by every caller
    (saves and polls) instead of being reset by each new client. None when the key is
    not set."""
    global _shared
    with _shared_lock:
        if _shared is None:
            _shared = client_from_env()
        return _shared
