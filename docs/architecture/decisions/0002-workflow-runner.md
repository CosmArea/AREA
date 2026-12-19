# ADR-0002: Run workflows in a loop inside the server process

| Status | Date | Source |
|---|---|---|
| Proposed, accepted when PR #122 is merged | 19 Dec 2026 | Runner in PR #122, review by Adrien |

## Why a record

The runner decides what the product does with no client open: whether a run can be lost, done twice, or
blocked by another one. Retries, event deduplication and the number of server processes all depend on it.

## Context

- Actions must be detected with every client closed, and one occurrence must not start a workflow forever.
- Triggers poll third-party APIs or the clock, and reactions wait on third-party APIs.
- The MVP is on 21 Dec 2026, with one server container and a few dozen workflows at most.
- ENG-ASYNC (#13) asks later for a separate worker and an existing queue.
