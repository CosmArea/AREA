"""The player config shared by the LoL actions, and the save-time Riot ID resolution.

A LoL action names a player by Riot ID (Name#TAG) and platform. When the workflow is
saved, the engine calls resolve_config, which turns the Riot ID into a stable puuid
through ACCOUNT-V1 and stores it in the config, so polls never resolve it again. An
unknown Riot ID is refused at save time with a clear error. Neither the Riot ID nor the
puuid ever appears in an error message (personal data).
"""

from typing import Any
from urllib.parse import quote

from pydantic import BaseModel, Field, ValidationError, field_validator

from src.workflows.errors import WorkflowValidationError
from src.workflows.event import WorkflowEvent

from .client import PLATFORMS, RiotClient, RiotError, RiotNotFound, shared_client

# ACCOUNT-V1 returns the same account data on americas, asia and europe, and refuses sea
# (verified: 403). Resolving on one fixed region is therefore correct for every platform
# and sidesteps the sea refusal; the platform is kept for the actions' own endpoints.
ACCOUNT_REGION = "europe"

# Injected into the JSON schema so the clients render the platform as a pre-filled choice.
_PLATFORM_ENUM: dict[str, Any] = {"enum": sorted(PLATFORMS)}


class RiotPlayerConfig(BaseModel):
    """The config shared by every LoL action: a player, resolved to a puuid at save."""

    riot_id: str = Field(description="The player's Riot ID, as Name#TAG")
    platform: str = Field(json_schema_extra=_PLATFORM_ENUM)
    puuid: str | None = Field(default=None, description="Resolved at save, not submitted")

    @field_validator("riot_id")
    @classmethod
    def _riot_id_shape(cls, value: str) -> str:
        name, sep, tag = value.partition("#")
        if not sep or not name.strip() or not tag.strip():
            raise ValueError("a Riot ID must look like Name#TAG")
        return value

    @field_validator("platform")
    @classmethod
    def _known_platform(cls, value: str) -> str:
        if value not in PLATFORMS:
            choices = ", ".join(sorted(PLATFORMS))
            raise ValueError(f"unknown platform, expected one of: {choices}")
        return value


def resolve_riot_id(client: RiotClient, riot_id: str) -> str:
    """Resolves a Riot ID (Name#TAG) to its puuid through ACCOUNT-V1."""
    name, _, tag = riot_id.partition("#")
    # safe="": a '/' in the name or tag must stay inside its path segment.
    path = f"/riot/account/v1/accounts/by-riot-id/{quote(name.strip(), safe='')}/{quote(tag.strip(), safe='')}"
    try:
        body = client.get_regional(ACCOUNT_REGION, path)
    except RiotNotFound:
        raise WorkflowValidationError("this Riot ID does not exist") from None
    except RiotError as err:
        raise WorkflowValidationError(f"could not resolve the Riot ID ({err})") from None
    puuid = body.get("puuid") if isinstance(body, dict) else None
    if not isinstance(puuid, str) or not puuid:
        raise WorkflowValidationError("Riot sent an unexpected answer")
    return puuid


class RiotEvent(WorkflowEvent[RiotPlayerConfig]):
    """Base for the LoL actions: resolves the Riot ID to a puuid when the workflow is saved."""

    @classmethod
    def config_type(cls) -> type[RiotPlayerConfig]:
        return RiotPlayerConfig

    def resolve_config(
        self, config: dict[str, Any], stored: dict[str, Any] | None
    ) -> dict[str, Any]:
        cfg = RiotPlayerConfig(**config)
        if stored is not None:
            try:
                previous = RiotPlayerConfig(**stored)
            except ValidationError:
                previous = None
            # The player is unchanged: keep the stored puuid and do not call Riot, so
            # toggling or renaming the workflow works even when Riot does not answer.
            # The submitted puuid is ignored: only the stored one is trusted.
            if (
                previous is not None
                and previous.puuid
                and previous.riot_id == cfg.riot_id
                and previous.platform == cfg.platform
            ):
                return {**config, "puuid": previous.puuid}
        client = shared_client()
        if client is None:
            raise WorkflowValidationError("the Riot service is off: RIOT_API_KEY is not set")
        return {**config, "puuid": resolve_riot_id(client, cfg.riot_id)}
