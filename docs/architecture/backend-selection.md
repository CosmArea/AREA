# Back-end technology selection

| Status | Decided | Source |
|---|---|---|
| Accepted | Meeting #1, 30 Nov 2026 | "Stacks comparison" document in Linear, made by the whole team |

## Context

The application server holds all the business logic: accounts and external login, service subscriptions
with their delegated tokens, the workflow engine, and the hooks that detect Actions with no client open.
It serves an OpenAPI description of its HTTP API, which is the contract between the server and the two
clients built in parallel.

## Criteria

| Criterion | What we check |
|---|---|
| **OpenAPI** | The OpenAPI description and a browsable interface come from the code, so they cannot drift from it. |
| **Validation** | Workflows and requests are validated before our code runs, with clear errors. |
| **Security** | Input validation, OAuth2 / JWT support, dependency scanning, how much security code we write by hand. |
| **Integrations** | Ready-made SDKs for the third-party services, OAuth2 clients, JSONata, AI providers. |
| **Delivery** | How fast the team can build and maintain it within the project. |
| **Performance** | Enough for polling hooks and concurrent workflow runs, mostly I/O bound. |

## Comparison

| | OpenAPI | Validation | Security | Integrations | Delivery | Performance |
|---|---|---|---|---|---|---|
| **Python + FastAPI** | Yes: generated natively, Swagger UI included | Yes: Pydantic models | Yes | Yes: richest SDK ecosystem | Yes: well known, clean syntax | Partly: slowest runtime, GIL; async covers our I/O |
| **Go** | Partly: needs extra tooling | Partly: mostly hand-written | Partly | Partly: fewer ready-made SDKs | Partly: fast to implement, verbose error handling | Yes: goroutines, better performance |
| **Rust** | Partly: needs extra tooling | Yes: strong typing | Partly | No: younger web and SaaS ecosystem | No: steep learning curve, slow compiles | Yes: high performance |

**Security, per candidate:**

- **FastAPI:** Pydantic rejects malformed input (HTTP 422) before our code runs. OAuth2 and JWT helpers are
  built in. Dependencies are checked with `pip-audit` and Dependabot.
- **Go:** strict typing and the official `govulncheck`. Input validation and OAuth2 flows are mostly
  hand-written or third-party, which leaves more room for mistakes.
- **Rust:** memory safety by design and `cargo audit`. The web authentication crates are younger and less
  reviewed, and the long ramp-up invites insecure shortcuts.

## Decision

**Python with FastAPI, and Pydantic for the models.**

- The OpenAPI description and its browsable interface are generated from the code, which the subject
  requires and the clients depend on (#28).
- Pydantic validates a workflow when it is saved, which the subject also requires (#7).
- The Python ecosystem has the SDKs our services need, and the team already knows the language.
- Its performance cost does not matter here: hooks and workflow runs mostly wait on third-party APIs, which
  async handles.

The rejected options are rejected for this project, not in general. Go would suit a CPU-bound service with
fewer integrations. Rust would suit a long-lived system where performance and memory safety outweigh
development speed.

## Evidence

No exploratory code yet for the back end.

## Consequences

- Hooks and workflow runs use async I/O. CPU-heavy work, if any, goes to a separate worker (ENG-ASYNC, #13).
- Dependencies are pinned and scanned with `pip-audit` in CI.
- The docs tooling (`tools/docs/`) is already in Python, so the team uses one language on the server side.
