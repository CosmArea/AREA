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

## Connect a chat

Nobody types a chat id: the user connects their own chat, and their workflows only ever read and write
that one.

1. On the Services page (web or mobile), **Connect Telegram** opens `https://t.me/<bot>?start=<token>`.
2. The user presses **Start** in Telegram, which sends `/start <token>` to the bot from their chat.
3. The bot links the chat to the user the token was made for, and answers in French or in English
   with that account's masked e-mail address. The Services page shows Telegram as connected.

**Disconnect** deletes the chat id, and the link if one was not opened yet. Sending `/disconnect` to the
bot does it from Telegram, for every account the chat is connected to. The routes are those of the OAuth2 services: `GET /services`,
`GET /services/telegram/connect` and `DELETE /services/telegram`.

| Protection | How |
| --- | --- |
| The link cannot be guessed | 32 random bytes |
| It works once | Using it deletes its row, in the same transaction as the link: two uses at once link one chat |
| It expires | After 10 minutes; a new link also replaces the previous one |
| A database leak does not give usable links | Only the SHA-256 hash of the token is stored |
| Response time tells nothing about the token | It is found by its hash, never compared character by character |
| It stays out of workflows, runs and logs | The bot's worker handles `/start <token>` before any workflow sees it |

!!! warning "Only open a link you asked for yourself"
    The link proves who created it, not who opens it. If someone sends you theirs and you press
    **Start**, your chat is connected to **their** account: their workflows read what you write to the bot,
    and can write to you. This is why the bot names the account. If it is not yours, send `/disconnect`.
    The attack can be replayed: see [Security evidence](../architecture/security.md).

Only private chats can be connected: in a group, the messages of every member would reach the user's
workflows. The same chat can be connected to several AREA accounts. The chat id is stored as the access
token of the service (see [OAuth2 tokens](../architecture/oauth-tokens.md)).

## Action: Message received

Type `telegram.message_received`. Starts the workflow when its owner sends a message to
the bot from the chat they connected.

| Config key | Required | Meaning |
| --- | --- | --- |
| `filter` | no | A `/command` the message must start with, or a keyword it must contain (case ignored). |

Published keys: `text`, `chat_id`, `message_id`, `date`. The text is passed on as data, never
evaluated. Messages without text (photos, stickers...) are ignored.

Each workflow gets its own subscription to its owner's chat when it is loaded. When the workflow is
saved again, disabled or deleted, the old subscription is dropped with it. When the owner connects
another chat or disconnects Telegram, the workflow follows within seconds, without a restart.

`/start <text>` and `/disconnect` are reserved for connecting a chat and never start a workflow.

## REAction: Send message

Type `telegram.send_message`. Sends plain text (no Markdown or HTML) to the chat its owner
connected. Without one, the run fails with "Telegram is not connected".

| Config key | Required | Meaning |
| --- | --- | --- |
| `text` | no | The text to send. Without it, the node's input is sent: a string, or its `text` key. An empty text is refused. |

Published key: `message_id`.

**Long texts:** a message holds at most 4096 characters, so a longer text is split into
4096-character parts sent in order. `message_id` is the last part's.

**Blocked bot:** if the user blocked the bot (error 403), the run fails and is not retried, and the
Services page asks to reconnect Telegram. Pressing **Start** again unblocks the bot.

## Example

Echo every message that starts with `/echo`:

```json
{
  "workflow": {},
  "nodes": [
    {
      "id": "start", "type": "control", "control": "start", "next": "send",
      "event-type": "telegram.message_received",
      "config": {"filter": "/echo"}
    },
    {
      "id": "send", "type": "reaction", "next": "end",
      "reaction-type": "telegram.send_message"
    },
    {"id": "end", "type": "control", "control": "end"}
  ]
}
```
