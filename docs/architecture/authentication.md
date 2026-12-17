# Authentication

| Status | Version | Owner |
|---|---|---|
| Draft for the MVP | 17 Dec 2026 | Omar ([#45](https://github.com/CosmArea/AREA/issues/45)) |

Two different questions, kept apart:

- **Who is the user?** Local accounts (email and password) today; external login through OpenID
  Connect next (C6, [#23](https://github.com/CosmArea/AREA/issues/23)).
- **What may AREA do on their behalf?** OAuth2 subscriptions to services, with tokens stored for the
  hooks that run while the user is away (C3, [#6](https://github.com/CosmArea/AREA/issues/6)).
