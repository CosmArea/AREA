# Open-Meteo

The Open-Meteo service reads the weather from [open-meteo.com](https://open-meteo.com/). It needs no
account and no key, so there is nothing to set up.

Both components take a place as coordinates:

| Config key | Required | Meaning |
| --- | --- | --- |
| `latitude` | yes | From -90 to 90. |
| `longitude` | yes | From -180 to 180. |

## Action: Temperature threshold

Type `open_meteo.temperature_threshold`. Starts the workflow when the temperature crosses a limit.

| Config key | Required | Meaning |
| --- | --- | --- |
| `direction` | yes | `above` or `below`. |
| `threshold` | yes | The limit, in °C. |

Published keys: `temperature`, `threshold`, `direction`, `measured_at` (local time of the place).

It fires once per crossing, then again only after the temperature came back to the other side. The first
reading only tells on which side the temperature is, so saving the workflow or restarting the server
does not fire it. A crossing that happens while the server is stopped is missed.

Open-Meteo updates the current weather every 15 minutes, so each workflow calls it once per 15 minutes.
After a failed call, it tries again a minute later.

## REAction: Weather forecast

Type `open_meteo.weather_forecast`. Publishes the forecast of a day.

| Config key | Required | Meaning |
| --- | --- | --- |
| `day` | no | `today` (default) or `tomorrow`, in the timezone of the place. |

Published keys: `date`, `temperature_min`, `temperature_max`, `rain_probability` and `text`, a sentence
such as `Weather on 2026-12-21: 4.5 to 11.9 °C, 100% chance of rain`. A Telegram message can follow it
directly, since it sends the `text` of its input.

If Open-Meteo does not answer within 10 seconds or sends an error, the run fails.

## Example

Every morning at 07:30, send the forecast of the day on Telegram:

```json
{
  "workflow": {},
  "nodes": [
    {
      "id": "start", "type": "control", "control": "start", "next": "forecast",
      "event-type": "timer.daily_at",
      "config": {"time": "07:30", "timezone": "Europe/Paris"}
    },
    {
      "id": "forecast", "type": "reaction", "next": "send",
      "reaction-type": "open_meteo.weather_forecast",
      "config": {"latitude": 48.58, "longitude": 7.75}
    },
    {
      "id": "send", "type": "reaction", "next": "end",
      "reaction-type": "telegram.send_message",
      "config": {"chat_id": 123456789}
    },
    {"id": "end", "type": "control", "control": "end"}
  ]
}
```
