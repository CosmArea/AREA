# Core architecture

| Status | Version | Owner |
|---|---|---|
| Draft for the MVP | 17 Dec 2026 | Omar ([#45](https://github.com/CosmArea/AREA/issues/45)) |

This page is the entry point to the core architecture: what runs where, how a request and a workflow
travel through the system, and what is built today versus planned. Each part has its own page:

- [Persistence model](persistence.md): tables, keys and what each one stores.
- [Workflow execution](workflow-execution.md): the engine, triggers, data between nodes, failure semantics.
- [Authentication](authentication.md): local accounts, tokens, and the external login to come.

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
| Hook scheduler | Polls each enabled workflow's trigger and starts a run when it fires | planned (C5, [#8](https://github.com/CosmArea/AREA/issues/8)) |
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
JWT signing secret, the web client's origin for CORS.
