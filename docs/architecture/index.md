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
