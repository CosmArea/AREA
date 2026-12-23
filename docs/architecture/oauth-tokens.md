# OAuth2 tokens

AREA talks to external accounts for two reasons, kept apart in the code and in the database:

| | Logging in | Connecting a service |
|---|---|---|
| Question answered | Who is the user? | What may AREA do for them? |
| Started from | The login page, nobody is logged in yet | The Services page, by a logged-in user |
| `state` audience | `login:<service>` | `oauth:<service>`, and it names the user |
| Kept in the database | The account's id, in `user_identities` | The tokens, in `subscriptions` |
| Token | Read once, then dropped | Used by the workflows while the user is away |

Logging in with GitHub therefore does not connect the GitHub service, and disconnecting the service
does not change how the user logs in.

## Identity linking

An external account is linked to an AREA account by **provider and stable id** (GitHub's numeric id),
never by email: an email can change hands, the id cannot.

1. The id is already linked: the user logs in to that AREA account.
2. The id is new and its verified email is free: a new AREA account is created and linked.
3. The id is new but an AREA account uses the email: the login is refused (`email_taken`).

The full login flow is in [Authentication](authentication.md#log-in-with-github).

## Life of a service token

A user has at most one connection per service: one row of `subscriptions`.

```mermaid
stateDiagram-v2
    [*] --> Connected: the user authorizes AREA
    Connected --> Connected: refreshed 5 minutes before it expires
    Connected --> ToReconnect: the service refuses the access
    ToReconnect --> Connected: the user connects again
    Connected --> [*]: the user disconnects
    ToReconnect --> [*]: the user disconnects
```

| State | Row in `subscriptions` | `GET /services` |
|---|---|---|
| Not connected | None | `connected: false`, `needs_reconnect: false` |
| Connected | With an `access_token` | `connected: true`, `needs_reconnect: false` |
| To reconnect | With its tokens emptied | `connected: false`, `needs_reconnect: true` |

Telegram has no OAuth2: its `access_token` is the id of the chat the user connected (see
[Telegram](../services/telegram.md#connect-a-chat)). It has the same states, never expires, and has to be
reconnected when the user blocks the bot.

The runner reads the tokens from the database at every tick and hands each workflow those of its owner
only, so a refreshed token is used at the next tick. A workflow whose service has to be reconnected
fails until the user does it.

## Refresh

A background task (`server/src/oauth/refresh.py`) looks every minute for the tokens that expire within
5 minutes and asks the provider for new ones. It runs with the workflow runner: `RUNNER_ENABLED=0` turns
both off.

| Choice | Reason |
|---|---|
| A task of its own, not the runner's loop | A slow provider never delays the workflows |
| Ahead of time, not when a call fails | The services run in threads and only ever read a valid token |
| 5 minutes ahead | Longer than a run (60 seconds by default), with several tries left if the provider is down |
| Lock on the row (`FOR UPDATE SKIP LOCKED`) | Two servers never send the same refresh token: some providers accept it once, and a second use would lose the connection |

When the provider sends a new refresh token, it replaces the old one. Otherwise the old one is kept.
A token without an expiry date, such as GitHub's, is never refreshed.

## When something fails

Only the service itself can end a connection. Any other failure keeps the tokens.

| What happens | Result |
|---|---|
| The provider answers `invalid_grant` to a refresh (access revoked, refresh token expired) | To reconnect |
| The token expired and there is no refresh token | To reconnect |
| A service refuses the token during a poll or a run (401) | To reconnect, and the run is recorded as failed |
| The provider is down or answers something unexpected | Tokens kept, tried again a minute later |
| The provider refuses AREA's own settings (`invalid_client`) | Tokens kept, tried again, logged as an error |
| The service is no longer configured on this server | Tokens kept |

A 401 only counts when the refused token is still the stored one: a run that started before a
reconnection cannot erase the new tokens.

The tokens and the client secrets never appear in the logs, the API answers or the error messages.

## Add an OAuth2 service

1. Add its `Provider` to `KNOWN` in `server/src/oauth/providers.py`, and its row to `services` in a new
   migration.
2. Set `connection=OAuth2Connection("<slug>")` in the `INFO` of its package: the routes and both clients
   then offer to connect it.
3. Check how the provider gives a refresh token: some only do it when the authorization asks for it.
4. In the service's client, raise an error that inherits `credentials.TokenRefusedError` on a 401 and
   only then, as `GitHubTokenError` does. The runner does the rest.

A service connected in another way declares its own `ServiceConnection`
(`server/src/oauth/connection.py`), as `server/src/services/telegram/connection.py` does. The routes in
`server/src/api/routes/connections.py` never name a service, except to log in with GitHub.

## Known limits

- The tokens are stored as they are until encryption at rest
  ([#12](https://github.com/CosmArea/AREA/issues/12)).
- A refresh token that the provider deletes when it stays unused is only noticed at the next refresh.
- The connections are refreshed one after the other: enough for this project, to be made concurrent for
  many users.
- If the server stops between the provider's answer and the write to the database, a refresh token that
  works only once is lost, and the user has to connect again.
- The user sees a connection to make again on the Services page, but is not notified.
