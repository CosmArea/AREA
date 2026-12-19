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
