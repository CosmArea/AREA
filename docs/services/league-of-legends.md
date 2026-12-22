# League of Legends

The League of Legends service reads game data through the official
[Riot Games API](https://developer.riotgames.com/). It uses an API key, not OAuth2: one key for
the whole server, set in `.env`, never one per user.

The service is being built action by action. This page documents the API client they all share
(`server/src/services/riot/client.py`); the actions themselves are described here as they land.

## Setup

1. Create an API key on the [Riot Developer Portal](https://developer.riotgames.com/) (register,
   then *Apps* > *Create App*). A **development key** is enough for local work and expires every
   **24 hours**; a personal or production key needs a registered project.
2. Put it in `.env`: `RIOT_API_KEY=...`. Without a key the service is off and the rest of the
   server still starts.

The key is sent to Riot only in the `X-Riot-Token` header. It never appears in a URL, a log or an
error message, and it must never be committed nor shipped to the web or mobile clients. When Riot
refuses the key (401 or 403, for example an expired development key), the call fails with a clear
error asking for a new key.

## Routing

Every request host is built from a **routing value**, chosen in a closed list: anything outside
the list is refused before any request is sent.

| Kind | Host | Used by | Values |
| --- | --- | --- | --- |
| Platform | `https://<platform>.api.riotgames.com` | SUMMONER-V4, SPECTATOR-V5, LEAGUE-V4… | `br1`, `eun1`, `euw1`, `jp1`, `kr`, `la1`, `la2`, `me1`, `na1`, `oc1`, `ru`, `sg2`, `tr1`, `tw2`, `vn2` |
| Region | `https://<region>.api.riotgames.com` | MATCH-V5 | `americas`, `asia`, `europe`, `sea` |

A **platform** is one game server (`jp1` and `kr` are different servers, with different
players); a **region** groups several platforms behind one host, so both are reached through
`asia` for the endpoints that route by region.

ACCOUNT-V1 (the Riot ID lookup) also routes by region, but it refuses `sea` (answered 403 in
tests) and returns the same account data on `americas`, `asia` and `europe`: a lookup can use
any of those three, whatever the player's platform.

The region of a platform, for the endpoints that route by region (MATCH-V5):

| Region | Platforms |
| --- | --- |
| `americas` | `br1`, `la1`, `la2`, `na1` |
| `asia` | `jp1`, `kr` |
| `europe` | `eun1`, `euw1`, `me1`, `ru`, `tr1` |
| `sea` | `oc1`, `sg2`, `tw2`, `vn2` |

These lists are public constants of the client module (`PLATFORMS`, `REGIONS`,
`PLATFORM_REGIONS`), so the clients can offer them as pre-filled choices instead of a free text
field, and the action configs can declare them as a `Literal`.

## Riot ID resolution

A LoL action names a player by **Riot ID** (`Name#TAG`) and **platform**. When the workflow is
**saved**, the server resolves the Riot ID to a stable **puuid** through ACCOUNT-V1 and stores it
in the node config, so polls never resolve it again. An unknown Riot ID or platform is refused at
save time with a clear error. The lookup uses one fixed region (`europe`): ACCOUNT-V1 returns the
same account data on `americas`, `asia` and `europe`, and refuses `sea`.

This relies on the engine's `resolve_config` hook: an action may transform its config at save
time. Actions that do not override it store their definition exactly as submitted.

## Rate limits

A development key allows **20 requests per second** and **100 requests per 2 minutes**. When a
limit is reached, Riot answers **429** with a `Retry-After` header (in seconds), which the client
honors:

- a **short** wait (2 seconds or less) is slept through, then the request is retried (up to 3
  retries);
- a **longer** wait would block the runner, which waits for each poll before the next workflow:
  the client memorizes the deadline and **every call before it fails immediately, without
  contacting Riot**. Once the deadline passes, calls go through again.

The deadline is shared by every thread using the client, guarded by a lock. When `Retry-After` is
missing, the client waits 60 seconds by default.

## Privacy

A Riot ID (`Name#TAG`) and a puuid are personal data. They travel in the request path, so the
client never echoes a path in an error, and neither they nor the key appear in the logs.
