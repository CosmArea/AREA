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

## Evidence

Measured on 19 Dec 2026 on a development laptop (Apple Silicon), with PostgreSQL 16 in Docker:

| Test | Result |
|---|---|
| Idle tick with 10, 100 and 1000 workflows | 1 ms, 6 ms, 34 ms |
| All workflows firing in the same tick, until the last run is recorded | 81 ms, 100 ms, 659 ms |
| Server killed (`SIGKILL`) during a run, then restarted | The run stayed `running` forever. Since fixed: it is recorded `failed` at startup. New runs start normally. |
| Two server processes on one database, one event every 3 s for 13 s | 6 runs instead of 3: every run is done twice |
| A reaction blocked past the run timeout | Two runs overlapped. Since fixed: the workflow waits for its thread. |

So polling is not the limit at our scale: the delay of a run is at most one tick. The limits are the
single process and the state in memory.

## Consequences

- **One server process only.** The image starts a single Uvicorn worker. This must not change before the
  move to B or C.
- **An interrupted run is not run again.** Its first reactions may already have been sent, and a lost run
  is easier to explain than a message sent twice.
- **A service must bound its own calls.** A Python thread cannot be killed, so a stuck reaction blocks its
  workflow and holds a thread.
- **Events missed during a restart** depend on the trigger. Timers start counting again. Telegram keeps
  its position in the database.

## Under the rejected options

- **B:** the product would look the same to a user, but could run on several servers, with each trigger
  saving its state after every poll.
- **C:** `docker compose up` would start a broker and a worker. Stopping the worker would queue the runs
  instead of losing them.
- **D:** a daily workflow would cost nothing until its time, and each change of a workflow would have to
  update its schedule.
