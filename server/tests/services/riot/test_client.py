import logging
import threading

import httpx
import pytest

from src.services.riot import client as api

from .conftest import KEY, FakeRiot

PATH = "/lol/summoner/v4/summoners/by-puuid/some-puuid"
ACCOUNT_PATH = "/riot/account/v1/accounts/by-riot-id/some-name/some-tag"


def test_platform_routing_sends_the_key_in_the_header(riot: FakeRiot) -> None:
    riot.client().get_platform("euw1", PATH)

    request = riot.requests[0]
    assert request.url.host == "euw1.api.riotgames.com"
    assert request.url.path == PATH
    assert request.headers["X-Riot-Token"] == KEY
    assert request.headers["User-Agent"] == "AREA-server"


def test_regional_routing(riot: FakeRiot) -> None:
    riot.client().get_regional("europe", ACCOUNT_PATH)

    request = riot.requests[0]
    assert request.url.host == "europe.api.riotgames.com"
    assert request.url.path == ACCOUNT_PATH


@pytest.mark.parametrize("platform", ["euw", "EUW1", "europe", "evil.com", "ph2", "th2", ""])
def test_an_unknown_platform_is_refused_without_a_request(riot: FakeRiot, platform: str) -> None:
    with pytest.raises(api.RiotError, match="unknown Riot platform"):
        riot.client().get_platform(platform, PATH)
    assert riot.requests == []


@pytest.mark.parametrize("region", ["eu", "europe1", "euw1", ""])
def test_an_unknown_region_is_refused_without_a_request(riot: FakeRiot, region: str) -> None:
    with pytest.raises(api.RiotError, match="unknown Riot region"):
        riot.client().get_regional(region, ACCOUNT_PATH)
    assert riot.requests == []


def test_the_refused_value_is_not_echoed(riot: FakeRiot) -> None:
    """The value can hold personal data: the error lists the choices, not the input."""
    with pytest.raises(api.RiotError) as info:
        riot.client().get_platform("ZZZ-secret", PATH)
    assert "ZZZ-secret" not in str(info.value)


@pytest.mark.parametrize("path", ["no-slash", "/a/../b", ""])
def test_an_invalid_path_is_refused_without_a_request(riot: FakeRiot, path: str) -> None:
    with pytest.raises(api.RiotError, match="invalid Riot API path"):
        riot.client().get_platform("euw1", path)
    assert riot.requests == []


def test_a_riot_id_with_two_dots_is_not_refused(riot: FakeRiot) -> None:
    """URL-quoting keeps dots: only a real ".." segment is refused, not "a..b"."""
    riot.client().get_regional("europe", "/riot/account/v1/accounts/by-riot-id/a..b/tag")
    assert len(riot.requests) == 1


def test_a_control_character_is_a_clean_error(riot: FakeRiot) -> None:
    """httpx.InvalidURL is not an HTTPError: it must not escape RiotError."""
    with pytest.raises(api.RiotError, match="invalid Riot API path"):
        riot.client().get_platform("euw1", "/lol/x\x00y")
    assert riot.requests == []


def test_a_short_429_waits_then_retries(riot: FakeRiot) -> None:
    riot.responses = [
        httpx.Response(429, headers={"Retry-After": "1"}),
        httpx.Response(200, json={"ok": True}),
    ]

    assert riot.client().get_platform("euw1", PATH) == {"ok": True}
    assert riot.sleeps == [1]
    assert len(riot.requests) == 2


def test_a_short_429_gives_up_after_the_retries(riot: FakeRiot) -> None:
    riot.responses = [
        httpx.Response(429, headers={"Retry-After": "1"}) for _ in range(api.MAX_RETRIES + 1)
    ]

    with pytest.raises(api.RiotRateLimited):
        riot.client().get_platform("euw1", PATH)
    assert len(riot.requests) == api.MAX_RETRIES + 1
    assert riot.sleeps == [1] * api.MAX_RETRIES


def test_a_long_429_defers_every_call_until_the_deadline(riot: FakeRiot) -> None:
    riot.responses = [httpx.Response(429, headers={"Retry-After": "30"})]
    client = riot.client()

    with pytest.raises(api.RiotRateLimited, match="retry in 30 seconds"):
        client.get_platform("euw1", PATH)
    assert riot.sleeps == []

    # Before the deadline, no request is sent at all, on either routing.
    with pytest.raises(api.RiotRateLimited, match="retry later"):
        client.get_platform("euw1", PATH)
    with pytest.raises(api.RiotRateLimited, match="retry later"):
        client.get_regional("europe", ACCOUNT_PATH)
    assert len(riot.requests) == 1

    # After the deadline, the API is called again.
    riot.now += 31
    riot.responses = [httpx.Response(200, json={"ok": True})]
    assert client.get_platform("euw1", PATH) == {"ok": True}
    assert len(riot.requests) == 2


def test_a_429_without_retry_after_uses_the_default(riot: FakeRiot) -> None:
    riot.responses = [httpx.Response(429)]

    with pytest.raises(
        api.RiotRateLimited, match=f"retry in {api.DEFAULT_RETRY_AFTER_SECONDS} seconds"
    ):
        riot.client().get_platform("euw1", PATH)


@pytest.mark.parametrize("status", [401, 403])
def test_a_refused_key_has_a_clear_error(riot: FakeRiot, status: int) -> None:
    riot.failure = httpx.Response(status)

    with pytest.raises(api.RiotKeyRefused, match="invalid or expired"):
        riot.client().get_platform("euw1", PATH)


@pytest.mark.parametrize(
    ("failure", "reason"),
    [
        (httpx.Response(500), "answered 500"),
        (httpx.Response(200, text="not json"), "unexpected answer"),
        (httpx.ConnectError("down"), "did not answer: ConnectError"),
    ],
)
def test_failures_are_explained(
    riot: FakeRiot, failure: httpx.Response | httpx.HTTPError, reason: str
) -> None:
    riot.failure = failure

    with pytest.raises(api.RiotError, match=reason):
        riot.client().get_platform("euw1", PATH)


def test_a_404_is_a_not_found(riot: FakeRiot) -> None:
    riot.failure = httpx.Response(404)
    with pytest.raises(api.RiotNotFound, match="did not find"):
        riot.client().get_platform("euw1", PATH)


def test_the_key_never_appears_in_errors_or_logs(
    riot: FakeRiot, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    # Riot echoes the key in its answer: the error must not repeat it.
    riot.failure = httpx.Response(403, json={"key": KEY})

    with pytest.raises(api.RiotKeyRefused) as info:
        riot.client().get_platform("euw1", PATH)
    assert KEY not in str(info.value)
    assert KEY not in caplog.text


def test_personal_data_never_appears_in_errors(riot: FakeRiot) -> None:
    riot.failure = httpx.Response(500)

    with pytest.raises(api.RiotError) as info:
        riot.client().get_platform("euw1", "/lol/summoner/v4/summoners/by-puuid/SECRET-PUUID")
    assert "SECRET-PUUID" not in str(info.value)


def test_the_cooldown_is_shared_between_threads(riot: FakeRiot) -> None:
    riot.responses = [httpx.Response(429, headers={"Retry-After": "30"})]
    client = riot.client()
    with pytest.raises(api.RiotRateLimited):
        client.get_platform("euw1", PATH)

    errors: list[Exception] = []

    def call() -> None:
        try:
            client.get_platform("euw1", PATH)
        except api.RiotRateLimited as err:
            errors.append(err)

    threads = [threading.Thread(target=call) for _ in range(5)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(errors) == 5
    assert len(riot.requests) == 1  # no thread reached the API


def test_client_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RIOT_API_KEY", KEY)
    assert api.client_from_env() is not None

    monkeypatch.delenv("RIOT_API_KEY")
    assert api.client_from_env() is None

    monkeypatch.setenv("RIOT_API_KEY", "  ")
    assert api.client_from_env() is None


def test_every_platform_has_a_known_region() -> None:
    assert set(api.PLATFORM_REGIONS) == set(api.PLATFORMS)
    assert set(api.PLATFORM_REGIONS.values()) <= set(api.REGIONS)
