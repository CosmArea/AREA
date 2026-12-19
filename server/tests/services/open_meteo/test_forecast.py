import pytest

from src.services.open_meteo.client import OpenMeteoError
from src.services.open_meteo.forecast import WeatherForecast, WeatherForecastConfig

from .conftest import FakeOpenMeteo


def forecast(**config: str) -> WeatherForecast:
    reaction = WeatherForecast()
    place = {"latitude": 48.58, "longitude": 7.75}
    reaction.set_config(WeatherForecastConfig.model_validate(place | config))
    return reaction


def test_publishes_the_forecast_of_today_by_default(open_meteo: FakeOpenMeteo) -> None:
    output = forecast().execute(None)

    assert output == {
        "date": "2026-12-21",
        "temperature_min": 4.5,
        "temperature_max": 11.9,
        "rain_probability": 100,
        "text": "Weather on 2026-12-21: 4.5 to 11.9 °C, 100% chance of rain",
    }
    assert output.keys() == WeatherForecast.published_keys()
    assert open_meteo.queries[0]["forecast_days"] == "1"


def test_publishes_the_forecast_of_tomorrow(open_meteo: FakeOpenMeteo) -> None:
    text = forecast(day="tomorrow").execute(None)["text"]
    assert text == "Weather on 2026-12-22: 5 to 10.4 °C, 40% chance of rain"


def test_leaves_out_an_unknown_rain_probability(open_meteo: FakeOpenMeteo) -> None:
    open_meteo.daily["precipitation_probability_max"] = [None, None]
    output = forecast().execute(None)
    assert output["rain_probability"] is None
    assert output["text"] == "Weather on 2026-12-21: 4.5 to 11.9 °C"


def test_a_missing_day_fails_the_run(open_meteo: FakeOpenMeteo) -> None:
    open_meteo.daily = {key: values[:1] for key, values in open_meteo.daily.items()}
    with pytest.raises(OpenMeteoError, match="no forecast for tomorrow"):
        forecast(day="tomorrow").execute(None)
