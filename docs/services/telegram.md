# Telegram

The Telegram service talks to users through the AREA bot. It uses a bot token, not OAuth2.

## Setup

1. Create the bot with [@BotFather](https://t.me/BotFather) (`/newbot`). Keep privacy mode on.
2. Put its token in `.env`: `TELEGRAM_BOT_TOKEN=...`. Without a token, Telegram is off and the
   rest of the server still starts.

The backend then runs one worker that receives the bot's messages with `getUpdates` long polling.
It saves its position (the `telegram_state` table), so a restart never replays a message. Delivery
is at most once: the position is saved once a batch is handed to the workflows, so messages still
waiting in memory for a workflow's next poll are lost if the server stops in between.
 Messages from chats that no workflow listens to are ignored, and only their ids are
logged, never their text.

The bot token is part of every Bot API URL, so the server never logs those URLs.

## Action: Message received

Type `telegram.message_received`. Starts the workflow when the chat sends a message to the bot.


| Config key | Required | Meaning |
| --- | --- | --- |
| `chat_id` | yes | The chat to listen to. |
| `filter` | no | A `/command` the message must start with, or a keyword it must contain (case ignored). |

Published keys: `text`, `chat_id`, `message_id`, `date`. The text is passed on as data, never
evaluated. Messages without text (photos, stickers...) are ignored.

Each workflow gets its own subscription to its chat when it is loaded. When the workflow is saved
again, disabled or deleted, the old subscription is dropped with it.


## REAction: Send message

Type `telegram.send_message`. Sends plain text (no Markdown or HTML) to a chat.


| Config key | Required | Meaning |
| --- | --- | --- |
| `chat_id` | yes | The chat to write to. |
| `text` | no | The text to send. Without it, the node's input is sent: a string, or its `text` key. An empty text is refused. |

Published key: `message_id`.

**Long texts:** a message holds at most 4096 characters, so a longer text is split into
4096-character parts sent in order. `message_id` is the last part's.

**Blocked bot:** if the user blocked the bot (error 403), the run fails and is not retried.

!!! note
    Until chats are linked to accounts, `chat_id` is set in the workflow itself. Linking a chat
    from the clients with a deep link replaces it later.

## Example

Echo every message that starts with `/echo`:

```json
{
  "workflow": {},
  "nodes": [
    {
      "id": "start", "type": "control", "control": "start", "next": "send",
      "event-type": "telegram.message_received",

      "config": {"chat_id": 123456789, "filter": "/echo"}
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
