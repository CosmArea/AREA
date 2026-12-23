# Security evidence

| Status | Version | Owner |
|---|---|---|
| Draft, Telegram only | 23 Dec 2026 | Adrien ([#69](https://github.com/CosmArea/AREA/issues/69)) |

This page proves the protections of AREA: for each one, the attack it stops, how to replay it, what was
observed before and after, where the code is, and what it does not cover. How a feature works stays on
its own page.

The protections of the login (rate limits, PKCE, redirect allow list, replayed callbacks) will be added
here with [#14](https://github.com/CosmArea/AREA/issues/14).

| Attack | Before | Now |
|---|---|---|
| [Naming someone else's Telegram chat](#naming-someone-elses-telegram-chat) | Reads and writes in it | No access |
| [Sending your own Telegram link to someone](#sending-your-own-telegram-link-to-someone) | Unnoticed, no way out from Telegram | The bot names the account, `/disconnect` ends it |
| [Opening a Telegram link after disconnecting](#opening-a-telegram-link-after-disconnecting) | Connects a chat again | Refused |

In the scenarios, Mallory is the attacker and Bob the victim, each with their own Telegram account.

## How to replay

"Before" is an older commit of `main`, "now" is the current version. To run an older one, check it out in
a separate clone, with the same `.env` and an empty database.

Stop every other server that uses the same bot first: Telegram accepts only one per token.

The results below were observed locally on 23 Dec 2026, on each version of the server, with a simulated
Telegram API. The automated tests named in each section check the "now" half in CI.

## Naming someone else's Telegram chat

**Attack.** Each workflow named its chat by id (`chat_id`), and the server never checked whose chat it was.
Everyone talks to the same AREA bot, so knowing or guessing Bob's chat id was enough.

**Replay** (before: `239bc4b`)

1. Mallory saves a workflow "Message received" with Bob's `chat_id`, then "Send message" with her own.
2. She saves a second one the other way round: from her chat to Bob's.
3. Bob writes `bob secret` to the bot, then Mallory writes `hello from mallory`.

| | Before | Now |
|---|---|---|
| Bob writes `bob secret` | Mallory receives it | Mallory receives nothing |
| Mallory writes `hello from mallory` | Bob receives it from the bot | Only Mallory receives it |

**Protection** ([#160](https://github.com/CosmArea/AREA/pull/160)). Workflows no longer name a chat. They only
use the one their owner connected, by opening a single-use link from it. A `chat_id` left in a workflow
is ignored.

- Code: `server/src/services/telegram/event.py`, `reaction.py` and `link.py`.
- Test: `test_workflows_only_see_the_chat_of_their_owner` in `server/tests/test_telegram_link.py`.

**Limits.** Whoever controls Bob's Telegram account can connect his chat. Bob can also be tricked into
connecting it himself: this is the next attack.

## Sending your own Telegram link to someone

**Attack.** The link proves who created it, not who opens it. Mallory creates a link for her own account and
sends it to Bob. If he presses **Start**, his chat is connected to her account.

**Replay** (before: `7ed38b0`)

1. Mallory saves a workflow "Message received", then a transform `{"stolen": input.text}`.
2. She asks for a link with `GET /services/telegram/connect` and sends it to Bob without opening it.
3. Bob opens it and presses **Start**, then writes `bob secret`.
4. Bob sends `/disconnect`, then writes `after`. Mallory opens the history of her workflow.

| | Before | Now |
|---|---|---|
| The bot answers Bob | "Telegram is connected to your AREA account." | "This chat is now connected to the AREA account m\*\*\*@example.com. [...] Not your account? Send /disconnect." |
| Mallory reads `bob secret` | Yes | Yes, until Bob disconnects |
| Bob sends `/disconnect` | A message like any other, that Mallory reads too | "This chat is no longer connected to any AREA account." |
| Mallory reads `after` | Yes | No |

**Protection** ([#162](https://github.com/CosmArea/AREA/pull/162), raised in the review of #160). The bot names
the account it connected, and says what its workflows can do. The address is masked, so its owner
recognizes it without it being given away. `/disconnect` removes the chat from every account, without
needing access to any of them, and no workflow sees it. The link also works once and expires after 10
minutes.

- Code: `server/src/services/telegram/worker.py` (answers, `/disconnect`) and `link.py` (`masked`,
  `disconnect_chat`).
- Tests: `test_a_chat_disconnects_itself_and_no_workflow_sees_it` in
  `server/tests/services/telegram/test_worker.py`;
  `test_the_linked_account_is_named_without_giving_its_address` and
  `test_a_chat_leaves_every_account_but_no_other_chat_does` in `server/tests/test_telegram_link.py`.

**Limits.** The attack is made visible and reversible, not impossible.

- Bob has to read the bot's answer. Until he disconnects, Mallory reads what he writes.
- What she read before stays in the history of her workflow.
- Mallory can choose an address with the same first letter and domain as Bob's: the masked address is
  then the same as his.

## Opening a Telegram link after disconnecting

**Attack.** Bob asks for a link, does not open it, then disconnects Telegram. Someone who got that link (a
shared screen, the browser's history) opens it: their chat is connected to Bob's account although he
disconnected Telegram, and receives what his workflows send.

**Replay** (before: `7ed38b0`)

1. Connect Telegram. Then ask for a new link with `GET /services/telegram/connect`, without opening it.
2. Click **Disconnect**.
3. Open the link within 10 minutes.

| | Before | Now |
|---|---|---|
| The bot answers | "Telegram is connected to your AREA account." | "This link has expired or was already used. [...]" |
| The Services page shows | Connected | Not connected |

**Protection** ([#162](https://github.com/CosmArea/AREA/pull/162)). Disconnecting also deletes the link not
opened yet. If the link is being used at that moment, disconnecting waits, then removes the chat it
connected.

- Code: `disconnect_user` in `server/src/services/telegram/link.py`.
- Test: `test_disconnecting_cancels_the_link_not_opened_yet` in `server/tests/test_telegram_link.py`.

**Limits.** A link not opened yet stays valid for up to 10 minutes when the user neither disconnects nor
asks for a new one.
