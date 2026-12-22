# Persistence model

| Status | Version | Owner |
|---|---|---|
| Draft for the MVP | 17 Dec 2026 | Omar ([#45](https://github.com/CosmArea/AREA/issues/45)) |

All state lives in one PostgreSQL 16 database (see the persistence selection page for why). The schema
is plain SQL in `server/src/db/migrations/`, applied in file order by `server/src/db/migrate.py` when
the backend starts.

## Tables

```mermaid
erDiagram
    users ||--o{ subscriptions : has
    services ||--o{ subscriptions : "is subscribed through"
    users ||--o{ workflows : owns
    workflows ||--o{ runs : produces

    users {
        uuid id PK
        text email "unique, case-insensitive"
        text password_hash "Argon2"
        text confirmation_token_hash "SHA-256, cleared on confirm"
        timestamptz confirmed_at
    }
    services {
        serial id PK
        text slug "unique"
        text name
    }
    subscriptions {
        uuid id PK
        uuid user_id FK
        int service_id FK
        text access_token
        text refresh_token
        timestamptz expires_at
    }
    workflows {
        uuid id PK
        uuid user_id FK
        text name
        jsonb definition "the .awkfl document"
        boolean enabled
        timestamptz updated_at
    }

    runs {
        uuid id PK
        uuid workflow_id FK
        text status "pending, running, success, failed"
        jsonb payload
        text error
        timestamptz started_at
        timestamptz finished_at
    }
```

## Design choices

- **UUID keys** for everything a client can reference (users, subscriptions, workflows, runs), so ids
  cannot be guessed or counted. `services` keeps a small integer key: it is a fixed catalogue.
- **Email uniqueness** is a unique index on `lower(email)`. Registration relies on it alone: a
  `SELECT` before the `INSERT` would let two simultaneous requests both pass.
- **No secret stored in clear by the server itself:** passwords are Argon2 hashes, and the confirmation
  token is stored as a SHA-256 hash (a leaked database row cannot confirm an account).
- **Telegram:** the connected chat is a row of `subscriptions`, with the chat id as its access token.
  `telegram_link_tokens` holds the hash of the link a user is opening, at most one per user.
- **Cascading deletes** from `users`: deleting an account removes its subscriptions, workflows and runs.
  This is the base for account deletion (SEC-GDPR, [#16](https://github.com/CosmArea/AREA/issues/16)).
- **JSONB** for parameters and run payloads: their shape depends on the service, and the server
  validates them with Pydantic models before writing.

## Known gaps

These are known and scheduled, not oversights:

| Gap | Why it matters | Planned fix |
|---|---|---|
| `workflows` stored one action and one reaction | The workflow model is an `.awkfl` graph (conditions, several reactions) | Fixed: migration `002` stores the `.awkfl` document as JSONB ([#121](https://github.com/CosmArea/AREA/pull/121)) |
| `subscriptions` tokens are stored in clear | A database dump would expose every user's third-party access | Authenticated encryption, key outside the database (SEC-CRYPTO, [#12](https://github.com/CosmArea/AREA/issues/12)) |
| No table for already-seen events | A restart could make a trigger handle the same event again | Event identity store for deduplication (C5, [#81](https://github.com/CosmArea/AREA/issues/81)) |
| `runs` holds one payload, not per-node data | Run history should show what each node did | Per-node records when run history is built |
