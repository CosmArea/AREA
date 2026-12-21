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

No email is sent yet, so by default an account is confirmed at registration and logs in at once:
the clients log in right after registering. With `REQUIRE_EMAIL_CONFIRMATION=true`, the server asks
for the confirmation below, and writes the token to its logs instead of emailing it.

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

## Log in with GitHub

The web client's login page has a **Continue with GitHub** button. It uses the GitHub OAuth app of the
GitHub service, and the same callback, so nothing changes in the app's settings.

1. `GET /auth/github` gives the GitHub authorization page, asking only for `user:email`. Its `state` is
   a JWT whose audience is `login:github`: it names no user, and the callback tells it apart from a
   service connection (`oauth:github`) by that audience.
2. `GET /services/github/callback` exchanges the code, then reads the account's numeric id
   (`GET /user`) and its verified primary email (`GET /user/emails`).
3. The GitHub account opens the AREA account linked to its id (table `user_identities`), or a new
   account with its verified email, confirmed at once, with no password of its own. An account is
   never linked by email alone: when the email already has an AREA account, the login is refused
   (`email_taken`) and the user logs in with their password.
4. The login token is not kept: login and service connections stay apart. The user connects the GitHub
   service from Services, as any other service.
5. The server redirects (`303`) to `FRONTEND_URL/login#token=<AREA token>`, or `#error=refused`,
   `no_email`, `email_taken` or `unavailable`. The fragment never reaches a server, so the token stays
   out of logs and `Referer` headers. The redirect only ever goes to `FRONTEND_URL`.

Not done yet: linking GitHub to an existing account from its settings, PKCE, and the mobile client (it
needs a redirect to the app, #14).

## What comes next

| Item | Where |
|---|---|
| Check the JWT on every protected route (no route needs it yet) | With the first workflow endpoints |
| OAuth2 subscriptions, tokens refreshed before expiry | C3, [#6](https://github.com/CosmArea/AREA/issues/6) |
| External login with Google (OIDC), GitHub login on mobile | C6, [#23](https://github.com/CosmArea/AREA/issues/23) |
| PKCE for the mobile login, redirect allow list, rate limits | SEC-AUTH, [#14](https://github.com/CosmArea/AREA/issues/14) |
| Third-party tokens encrypted at rest | SEC-CRYPTO, [#12](https://github.com/CosmArea/AREA/issues/12) |
