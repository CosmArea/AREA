# Persistence technology selection

| Status | Decided | Source |
|---|---|---|
| Accepted | Meeting #1, 30 Nov 2026 | "Stacks comparison" document in Linear, made by the whole team |

## Context

The server stores users and their external identities, service subscriptions with their delegated OAuth2
tokens, workflows, the state hooks need to never handle the same event twice, and the records of every
workflow run. Several workers may read and write at the same time.

## Criteria

| Criterion | What we check |
|---|---|
| **Data model** | Relations between users, subscriptions and workflows; JSON for workflow definitions and node outputs. |
| **Concurrency** | Hooks, workers and the API writing at the same time without corrupting data. |
| **Security** | Access control, encryption of sensitive data, protection against injection. |
| **Tooling** | ORM support and migrations, backups, how easily it runs in Docker Compose. |
| **Operations** | What it costs to configure and maintain. |

## Comparison

| | Data model | Concurrency | Security | Tooling | Operations |
|---|---|---|---|---|---|
| **PostgreSQL** | Yes: UUID, JSON, arrays | Yes: stronger concurrency | Yes | Yes: best ORM support, auto-migrations | Partly: more to configure and maintain |
| **Custom NoSQL** (à la DynamoDB) | Partly: no fixed format, custom file format | Partly | No | No: everything to build | Partly: data editable by hand |
| **SQLite** | Partly: only basic types (TEXT, BLOB), no JSON type | No: weaker concurrency | No | Yes | Yes: no server to run |

**Security, per candidate:**

- **PostgreSQL:** roles and fine-grained `GRANT`s (the application user has no schema rights), TLS,
  parameterized queries through the ORM, row-level security, and `pgcrypto` for sensitive columns such as
  OAuth tokens.
- **Custom NoSQL:** access control, encryption and input checks would all be ours to build. Files editable by
  hand make tampering easy.
- **SQLite:** a plain file with no users or roles: access to the file means full read access. Encryption
  needs an extension (SQLCipher).

## Decision

**PostgreSQL.**

- Its JSON types fit workflow definitions and node outputs, and its relations fit users, subscriptions
  and workflows.
- It handles the API, the hooks and the workers writing at the same time.
- Its access control and encryption options support SEC-CRYPTO (#12) and SEC-GDPR (#16), and it has
  standard backup tools for SYS-BACKUP (#18).
- ORM support with migrations lets the schema evolve safely (#5).

The rejected options are rejected for this project, not in general. SQLite would suit a single-user tool
or an embedded client. A custom store would only make sense for a very specific access pattern that a
general database cannot serve.

## Evidence

No exploratory code yet for persistence.

## Consequences

- PostgreSQL runs as its own container in Docker Compose, with its data on a volume.
- The application connects with a role that cannot change the schema; migrations run with a separate role.
- Third-party tokens are encrypted before they are stored (SEC-CRYPTO).
