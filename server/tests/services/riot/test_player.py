"""The LoL player config and the save-time Riot ID resolution (ACCOUNT-V1)."""

from typing import Any

import httpx
import pytest

from src.services.riot.player import RiotEvent, RiotPlayerConfig, resolve_riot_id
from src.workflows.errors import WorkflowValidationError

from .conftest import FakeRiot

PUUID = "fake-puuid-for-tests"


class _TestEvent(RiotEvent):
    """A minimal concrete LoL event, to exercise the shared resolution."""

    def poll(self) -> bool:
        return False

    def fetch_content(self) -> Any | None:
        return None


def test_resolve_riot_id_returns_the_puuid(riot: FakeRiot) -> None:
    riot.responses = [
        httpx.Response(200, json={"puuid": PUUID, "gameName": "Name", "tagLine": "TAG"})
    ]

    assert resolve_riot_id(riot.client(), "Name#TAG") == PUUID
    request = riot.requests[0]
    # ACCOUNT-V1 on the fixed region, with the Riot ID quoted into the path.
    assert request.url.host == "europe.api.riotgames.com"
    assert request.url.path == "/riot/account/v1/accounts/by-riot-id/Name/TAG"


def test_resolve_riot_id_quotes_the_name(riot: FakeRiot) -> None:
    riot.responses = [httpx.Response(200, json={"puuid": PUUID})]

    resolve_riot_id(riot.client(), "a b#TAG")
    # url.path decodes the percent-encoding; the raw URL keeps it, which is what matters.
    assert "a%20b" in str(riot.requests[0].url)


def test_an_unknown_riot_id_is_refused(riot: FakeRiot) -> None:
    riot.failure = httpx.Response(404)
    with pytest.raises(WorkflowValidationError, match="does not exist"):
        resolve_riot_id(riot.client(), "Ghost#TAG")


def test_resolve_config_injects_the_puuid(riot: FakeRiot, monkeypatch: pytest.MonkeyPatch) -> None:
    riot.responses = [httpx.Response(200, json={"puuid": PUUID})]
    monkeypatch.setattr("src.services.riot.player.shared_client", lambda: riot.client())

    resolved = _TestEvent().resolve_config({"riot_id": "Name#TAG", "platform": "euw1"}, None)
    assert resolved == {"riot_id": "Name#TAG", "platform": "euw1", "puuid": PUUID}


def test_resolve_config_refuses_when_the_service_is_off(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("src.services.riot.player.shared_client", lambda: None)
    with pytest.raises(WorkflowValidationError, match="service is off"):
        _TestEvent().resolve_config({"riot_id": "Name#TAG", "platform": "euw1"}, None)


def test_resolve_config_keeps_the_stored_puuid_when_the_player_is_unchanged(
    riot: FakeRiot, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("src.services.riot.player.shared_client", lambda: riot.client())
    riot.failure = httpx.ConnectError("down")  # Riot does not answer
    stored = {"riot_id": "Name#TAG", "platform": "euw1", "puuid": "stored-puuid"}

    # the submitted config carries a wrong puuid: it must be ignored, and Riot not called
    resolved = _TestEvent().resolve_config({**stored, "puuid": "tampered"}, stored)
    assert resolved["puuid"] == "stored-puuid"
    assert riot.requests == []


def test_resolve_config_resolves_again_when_the_player_changed(
    riot: FakeRiot, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("src.services.riot.player.shared_client", lambda: riot.client())
    riot.responses = [httpx.Response(200, json={"puuid": "new-puuid"})]
    stored = {"riot_id": "Old#TAG", "platform": "euw1", "puuid": "old-puuid"}

    resolved = _TestEvent().resolve_config({"riot_id": "New#TAG", "platform": "euw1"}, stored)
    assert resolved["puuid"] == "new-puuid"
    assert len(riot.requests) == 1  # Riot was called


def test_resolve_riot_id_quotes_a_slash(riot: FakeRiot) -> None:
    riot.responses = [httpx.Response(200, json={"puuid": PUUID})]

    resolve_riot_id(riot.client(), "a/b#TAG")
    url = str(riot.requests[0].url)
    assert "a%2Fb" in url
    assert "/a/b/" not in url  # the slash must not become a path segment


def test_the_config_refuses_a_malformed_riot_id() -> None:
    with pytest.raises(ValueError, match="Name#TAG"):
        RiotPlayerConfig(riot_id="NoTag", platform="euw1")


def test_the_config_refuses_an_unknown_platform() -> None:
    with pytest.raises(ValueError, match="unknown platform"):
        RiotPlayerConfig(riot_id="Name#TAG", platform="ph2")


def test_the_platform_is_a_prefilled_choice() -> None:
    # The builder renders a Select from the schema's enum: no free-text platform.
    enum = RiotPlayerConfig.model_json_schema()["properties"]["platform"]["enum"]
    assert "euw1" in enum and "ph2" not in enum
