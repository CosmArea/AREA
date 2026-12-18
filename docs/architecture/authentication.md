# Authentication

| Status | Version | Owner |
|---|---|---|
| Draft for the MVP | 17 Dec 2026 | Omar ([#45](https://github.com/CosmArea/AREA/issues/45)) |

Two different questions, kept apart:

- **Who is the user?** Local accounts (email and password) today; external login through OpenID
  Connect next (C6, [#23](https://github.com/CosmArea/AREA/issues/23)).
- **What may AREA do on their behalf?** OAuth2 subscriptions to services, with tokens stored for the
  hooks that run while the user is away (C3, [#6](https://github.com/CosmArea/AREA/issues/6)).

## Local accounts

```mermaid
sequenceDiagram
    participant C as Client
    participant A as Server (/auth)
    participant DB as PostgreSQL

    C->>A: POST /auth/register {email, password}
    A->>DB: INSERT user (Argon2 hash, SHA-256 of a random token)
    A-->>C: 201 (409 if the email is taken)
    Note over A: the token is sent to the user (logged until email sending exists)
    C->>A: POST /auth/confirm {token}
    A->>DB: set confirmed_at, clear the token hash
    A-->>C: 200 (400 if unknown or already used)
    C->>A: POST /auth/login {email, password}
    A->>DB: read the user by lower(email)
    A-->>C: 200 {access_token} (401 wrong credentials, 403 not confirmed)
```

| Choice | Reason |
|---|---|
| Argon2 for passwords | Memory-hard, the current recommendation for password storage |
| Confirmation token stored as SHA-256 | A database leak does not give usable tokens; one use only |
| Same Argon2 check for unknown emails | Login takes the same time whether the email exists or not, so it does not reveal accounts |
| Same 401 for unknown email and wrong password | The message does not reveal accounts either |
| JWT (HS256), 1 hour, `sub` = user id | Stateless for the clients; secret from `JWT_SECRET`, never in the repository |

## What comes next

| Item | Where |
|---|---|
| Check the JWT on every protected route (no route needs it yet) | With the first workflow endpoints |
| OAuth2 subscriptions, tokens refreshed before expiry | C3, [#6](https://github.com/CosmArea/AREA/issues/6) |
| External login (Google OIDC, GitHub OAuth2), account linking | C6, [#23](https://github.com/CosmArea/AREA/issues/23) |
| PKCE for the mobile login, redirect allow list, rate limits | SEC-AUTH, [#14](https://github.com/CosmArea/AREA/issues/14) |
| Third-party tokens encrypted at rest | SEC-CRYPTO, [#12](https://github.com/CosmArea/AREA/issues/12) |
