# AREA mobile

The AREA mobile service is the AREA Android app itself. It needs no account to connect: the app is
already logged in to your AREA account.

## Action: Button pressed

Type `area_mobile.button_pressed`. Starts the workflow when you press its **Run** button in the app.
It takes no config.

Published keys: `pressed_at` (UTC time of the press, ISO 8601).

The app shows the Run button on the cards of the workflows that start with this Action. A press calls:

| Request | Answer |
| --- | --- |
| `POST /mobile/workflows/{id}/press` | `202`: the workflow starts at the runner's next tick, within a few seconds. |
| | `404`: no such workflow for this user. |
| | `409`: the workflow is off, or it doesn't start with this Action. |

Each press starts one run, in order: two quick presses run the workflow twice, one after the other.
Presses wait in the server's memory until their workflow's next poll, so the few accepted just before
a server restart are lost.

## Example

Press Run in the app to send a message on Telegram:

```json
{
  "workflow": {},
  "nodes": [
    {
      "id": "start", "type": "control", "control": "start", "next": "send",
      "event-type": "area_mobile.button_pressed"
    },
    {
      "id": "send", "type": "reaction", "next": "end",
      "reaction-type": "telegram.send_message",
      "config": {"chat_id": 123456789, "text": "Run from my phone"}
    },
    {"id": "end", "type": "control", "control": "end"}
  ]
}
```
