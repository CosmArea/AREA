"""Small client for the Open-Meteo forecast API (https://open-meteo.com/en/docs)."""

import logging
from typing import Any

import httpx
from pydantic import BaseModel, Field, ValidationError

API_URL = "https://api.open-meteo.com/v1/forecast"
TIMEOUT_SECONDS = 10

# httpx logs every request URL at INFO level, and ours contain the user's place.
logging.getLogger("httpx").setLevel(logging.WARNING)


class OpenMeteoError(Exception):
    """A call failed. The message holds the reason, never the coordinates."""


class Place(BaseModel):
    """The place a node is about, shared by the configs of the service."""

    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class Current(BaseModel):
    time: str
    temperature_2m: float


class Daily(BaseModel):
    """One value per day, today first."""

    time: list[str]
    temperature_2m_max: list[float]
    temperature_2m_min: list[float]
    precipitation_probability_max: list[int | None]


client = OpenMeteoClient()
