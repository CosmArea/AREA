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
    services ||--o{ workflows : "action / reaction"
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
        int action_service_id FK
        text action_type
        jsonb action_params
        int reaction_service_id FK
        text reaction_type
        jsonb reaction_params
        boolean enabled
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
- **Cascading deletes** from `users`: deleting an account removes its subscriptions, workflows and runs.
  This is the base for account deletion (SEC-GDPR, [#16](https://github.com/CosmArea/AREA/issues/16)).
- **JSONB** for parameters and run payloads: their shape depends on the service, and the server
  validates them with Pydantic models before writing.
