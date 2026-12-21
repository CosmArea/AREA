# Workflow runner

The runner makes saved workflows work with no client open. It runs inside the server process, starts
with it and stops with it (`server/src/runner/`).

## How it works

```mermaid
sequenceDiagram
    participant R as Runner (every tick)
    participant DB as PostgreSQL
    participant E as Engine
    R->>DB: enabled workflows (id, updated_at, definition)
    R->>E: load new or re-saved ones (Workflow.from_data)
    loop each loaded workflow not already running
        R->>E: poll_start()
        alt trigger fired
            R->>DB: runs: insert, status running
            R->>E: execute()
            R->>DB: runs: success + output, or failed + error
        end
    end
```

1. **Sync.** Every tick, the runner reads the enabled workflows. A workflow is loaded again only when its
   `updated_at` changed, so its trigger keeps its state between ticks (the time of the last interval,
   the last message seen). Disabled and deleted workflows are dropped.
2. **Poll.** Each loaded workflow's trigger is polled, in a worker thread so a slow poll does not block the
   server.
3. **Run.** A workflow whose trigger fired is run in its own task. A run row is written before the first
   node and closed after the last one, so the history shows runs in progress too. Clients read it with
   `GET /workflows/{id}/runs`.

## Failure semantics

| Situation | What happens |
|---|---|
| A node raises (partner API error, bad data) | The run is recorded `failed` with `ErrorType: message`. The next fire runs again. |
| A run takes longer than `RUNNER_RUN_TIMEOUT_SECONDS` | Recorded `failed` with `timed out after N seconds`. The thread cannot be killed: it finishes in the background, and the workflow is not polled again until it does. |
| A workflow is still running when its trigger is due again | It is not polled until the run ends: never two runs of one workflow at once. |
| A stored definition no longer loads (a service was removed) | It is skipped and logged, the other workflows keep running. |
| A poll raises | Logged, retried at the next tick. |
| The server stops | Runs in progress are awaited before the database closes. |
| The server is killed during a run | At the next start, the run is recorded `failed` with `interrupted: the server stopped during the run`. It is not run again: its reactions may already have been sent. |

There is no automatic retry yet: a failed run is recorded and the workflow waits for its next event.

## Event identity and restarts

Trigger state lives in memory. After a restart, every workflow is loaded fresh:

- **Timer triggers** start counting from the restart, so a tick missed while the server was down is not
  replayed.
- **Triggers that read a partner's events** (messages, issues) give each event a key (`event_key()`).
  The runner claims it in the `handled_events` table before running the workflow, so an event handed
  over again, after a restart or by a second runner, is skipped. Keys are purged after 30 days. See
  [Event deduplication](../architecture/event-deduplication.md).

## Settings

| Variable | Default | Meaning |
|---|---|---|
| `RUNNER_ENABLED` | `1` | `0` turns the runner off, and the Telegram polling that feeds it |
| `RUNNER_TICK_SECONDS` | `5` | Seconds between two polls of every trigger |
| `RUNNER_RUN_TIMEOUT_SECONDS` | `60` | A longer run is recorded as failed |
| `LOG_LEVEL` | `INFO` | Level of the server's own messages (`DEBUG`, `INFO`, `WARNING`, `ERROR`): the runner's at INFO tell when it starts and which events it skips |

## Limits

- **One server process.** Two processes would both run every workflow. The server image starts a single
  Uvicorn worker. Scaling out needs a lock per workflow or a job queue (ENG-ASYNC).
- **PostgreSQL must answer when the server starts.** The runner closes interrupted runs and loads the
  workflows first, so the server does not start without it. In Compose, the migrations already need it.
- **A stuck reaction blocks its workflow.** Its thread keeps a place in the shared thread pool, and
  stopping the server waits for it. Each service must set a timeout on its own calls.
- **Every workflow is polled every tick.** Fine for the project's scale. Many workflows with remote
  triggers would need per-trigger schedules.
