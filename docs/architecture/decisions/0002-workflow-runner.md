# ADR-0002: Run workflows in a loop inside the server process

| Status | Date | Source |
|---|---|---|
| Proposed, accepted when PR #122 is merged | 19 Dec 2026 | Runner in PR #122, review by Adrien |

## Why a record

The runner decides what the product does with no client open: whether a run can be lost, done twice, or
blocked by another one. Retries, event deduplication and the number of server processes all depend on it.
