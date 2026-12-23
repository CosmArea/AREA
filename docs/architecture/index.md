# Core architecture

| Status | Version | Owner |
|---|---|---|
| Draft for the MVP | 17 Dec 2026 | Omar ([#45](https://github.com/CosmArea/AREA/issues/45)) |

This page is the entry point to the core architecture: what runs where, how a request and a workflow
travel through the system, and what is built today versus planned. Each part has its own page:

- [Persistence model](persistence.md): tables, keys and what each one stores.
- [Workflow execution](workflow-execution.md): the engine, triggers, data between nodes, failure semantics.
- [Authentication](authentication.md): local accounts, tokens, and the external login to come.
- [OAuth2 tokens](oauth-tokens.md): connecting a service, refreshing its tokens, reconnecting.
- [Security evidence](security.md): the attacks we replayed, the protections and their limits.

The technology choices behind it are in the three selection pages (front-end, back-end, persistence).

## Components

```mermaid
flowchart LR
    web["Web client<br>React + Vite"]
    mobile["Mobile client<br>React Native (APK)"]
    subgraph server["Application server (FastAPI)"]
        api["HTTP API<br>/auth, /health, ..."]
        engine["Workflow engine<br>.awkfl nodes"]
        hooks["Hook scheduler<br>polls triggers"]
        services["Services<br>Timer, Discord, Telegram, ..."]
    end
    db[("PostgreSQL 16")]
    third["Third-party APIs"]

    web -->|JSON over HTTP| api
    mobile -->|JSON over HTTP| api
    api --> db
    hooks --> engine
    engine --> services
    services --> third
    engine --> db
```

All business logic lives in the server. The clients only call the HTTP API described by the served
OpenAPI document; they never talk to the database or to third-party APIs.

| Component | Role | Code |
|---|---|---|
| HTTP API | Accounts, workflows, service discovery, run history | `server/src/api/` |
| Workflow engine | Parses and validates `.awkfl` files, runs nodes in order | `server/src/workflows/` |
| Services | Actions (events) and REActions, one package per service | `server/src/services/` |
| Runner (hook scheduler) | Polls each enabled workflow's trigger, runs the ones that fire and records each run | `server/src/runner/` ([#122](https://github.com/CosmArea/AREA/pull/122)) |
| Database | Users, subscriptions, workflows, runs | `server/src/db/migrations/` |

## Containers

Docker Compose builds and runs everything (`docker compose up`):

| Service | Image | Port | Notes |
|---|---|---|---|
| `backend` | `server/Dockerfile` | 8000 | Applies the SQL migrations, then starts Uvicorn. Healthy once `/health` answers. |
| `web` | `website/Dockerfile` | 5173 | Starts once the backend is healthy. |
| `mobile-build` | `mobile/Dockerfile` | none | Builds the Android APK into `./artifacts`, then exits. |
| `postgres` | `postgres:16` | 5432 | Data in the `postgres_data` volume. |

Configuration comes from the root `.env` file (template: `.env.example`): database credentials, the
JWT signing secret, the web client's origin for CORS, and the runner settings (`RUNNER_*`).

## A workflow run, end to end

```mermaid
sequenceDiagram
    participant S as Runner
    participant W as Workflow (engine)
    participant E as Trigger event (e.g. Timer)
    participant R as Reaction (e.g. Discord)
    participant DB as PostgreSQL

    loop every poll interval
        S->>W: poll_start()
        W->>E: poll()
        E-->>W: fired?
    end
    S->>W: execute()
    W->>E: fetch_content()
    E-->>W: event data (JSON)
    W->>W: if / transform nodes (JSONata)
    W->>R: execute(input)
    R-->>W: output (JSON)
    W-->>S: last node output
    S->>DB: record the run: success with the output, or failed with the error
```

No client needs to be open: the runner works inside the server process. Clients read the history with
`GET /workflows/{id}/runs`.

## What exists today

| Part | State |
|---|---|
| Docker Compose, CI (lint, tests, build, `ci-ok` gate), docs site | Merged |
| Database schema and migration runner | Merged |
| Local accounts: register, confirm, login | Merged |
| OpenAPI description with conformance checks | Merged ([#115](https://github.com/CosmArea/AREA/pull/115)) |
| Workflow engine | Merged ([#112](https://github.com/CosmArea/AREA/pull/112)) |
| Workflow validation when loaded | Merged ([#117](https://github.com/CosmArea/AREA/pull/117)) |
| References to undeclared keys refused at save | Merged ([#127](https://github.com/CosmArea/AREA/pull/127)) |
| Timer service | Merged ([#114](https://github.com/CosmArea/AREA/pull/114), [#123](https://github.com/CosmArea/AREA/pull/123)) |
| Telegram service: message received, send message | Merged ([#109](https://github.com/CosmArea/AREA/pull/109)) |
| Open-Meteo service: temperature threshold, weather forecast | Merged ([#128](https://github.com/CosmArea/AREA/pull/128)) |
| Workflow API: save, list, read, replace, delete | Merged ([#121](https://github.com/CosmArea/AREA/pull/121)) |
| Runner and run history | Merged ([#122](https://github.com/CosmArea/AREA/pull/122)) |
| Service discovery (`GET /about.json`) and recent runs (`GET /runs`) | In review |
| Event deduplication | Merged ([#133](https://github.com/CosmArea/AREA/pull/133)) |
| OAuth2 subscriptions: GitHub connection | Merged ([#131](https://github.com/CosmArea/AREA/pull/131)) |
| OAuth2 subscriptions: tokens refreshed, reconnection | In review |
| Web and mobile clients beyond the templates | Planned for the MVP |
