import httpx
import pytest

from src.services.open_meteo import client as api

from .conftest import FakeOpenMeteo

STRASBOURG = api.Place(latitude=48.58, longitude=7.75)


def test_asks_for_the_place_in_its_own_timezone(open_meteo: FakeOpenMeteo) -> None:
    open_meteo.temperatures = [10.9]

    assert api.client.current(STRASBOURG).temperature_2m == 10.9
    assert open_meteo.queries == [
        {
            "latitude": "48.58",
            "longitude": "7.75",
            "timezone": "auto",
            "current": "temperature_2m",
        }
    ]
