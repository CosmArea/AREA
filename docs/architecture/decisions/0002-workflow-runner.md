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

## Options

### A. A loop in the server process, trigger state in memory (chosen)

- Nothing to deploy besides the server, and a trigger keeps its state between two polls.
- A restart loses the trigger state, and two server processes would both run every workflow.

### B. The same loop, with its state and a lock per workflow in PostgreSQL

- Several processes can share the work, and a restart resumes where it stopped.
- Every trigger must describe its state as data, which no service does yet.

### C. A job queue with a separate worker

- The worker stops, restarts and scales apart from the API, and waiting jobs are kept.
- It adds a broker and a second process to build, deploy and explain before the engine itself has proved
  itself. It still needs option B's event identity to avoid duplicates.

### D. One schedule per trigger instead of polling them all

- No useless poll for a workflow that fires once a day.
- Most of our triggers watch a partner, so they poll anyway. Only the Timer would gain.

## Decision

Option A for the MVP. Every `RUNNER_TICK_SECONDS`, the loop polls the enabled workflows and runs the ones
that fire, each in its own task, never two runs of one workflow at once. Every run is recorded.

We move to C with ENG-ASYNC, keeping the same run records. B's event identity (#81) comes first, because
every option needs it.
