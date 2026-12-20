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


@pytest.mark.parametrize(
    ("failure", "reason"),
    [
        (httpx.Response(429, json={"error": True, "reason": "limit"}), "answered 429"),
        (httpx.Response(503, text="down"), "did not answer"),
        (httpx.Response(200, json={"current": {"time": "now"}}), "unexpected answer"),
        (httpx.Response(200, json={}), "unexpected answer"),
        (httpx.Response(200, json=[]), "answered 200"),
        (httpx.ConnectTimeout("slow"), "ConnectTimeout"),
    ],
)
def test_failures_are_explained_without_the_place(
    open_meteo: FakeOpenMeteo, failure: httpx.Response | httpx.HTTPError, reason: str
) -> None:
    open_meteo.failure = failure

    with pytest.raises(api.OpenMeteoError, match=reason) as info:
        api.client.current(STRASBOURG)
    assert "48.58" not in str(info.value)
