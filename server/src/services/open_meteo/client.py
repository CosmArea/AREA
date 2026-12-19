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


class OpenMeteoClient:
    def __init__(self, http: httpx.Client | None = None) -> None:
        self._http = http if http is not None else httpx.Client(timeout=TIMEOUT_SECONDS)

    def current(self, place: Place) -> Current:
        body = self._get(place, {"current": "temperature_2m"})
        return self._read(Current, body.get("current"))

    def daily(self, place: Place, days: int) -> Daily:
        fields = [name for name in Daily.model_fields if name != "time"]
        body = self._get(place, {"daily": ",".join(fields), "forecast_days": days})
        return self._read(Daily, body.get("daily"))

    def _get(self, place: Place, params: dict[str, Any]) -> dict[str, Any]:
        # timezone=auto: the days and times are those of the place, not UTC.
        query = {**place.model_dump(include={"latitude", "longitude"}), "timezone": "auto"}
        try:
            response = self._http.get(API_URL, params=query | params)
            body = response.json()
        except (httpx.HTTPError, ValueError) as err:
            raise OpenMeteoError(f"Open-Meteo did not answer: {type(err).__name__}") from None
        if response.status_code != 200 or not isinstance(body, dict):
            raise OpenMeteoError(f"Open-Meteo answered {response.status_code}")
        return body

    @staticmethod
    def _read[T: BaseModel](model: type[T], data: Any) -> T:
        try:
            return model.model_validate(data)
        except ValidationError:
            raise OpenMeteoError("Open-Meteo sent an unexpected answer") from None


client = OpenMeteoClient()
