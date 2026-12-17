# Workflow execution

| Status | Version | Owner |
|---|---|---|
| Draft for the MVP | 17 Dec 2026 | Omar ([#45](https://github.com/CosmArea/AREA/issues/45)) |

This page explains how a workflow runs on the server. The node types and the file format are in the
Workflows section; how to add an event or a reaction type is in the engine guide
(`docs/workflows/workflow-engine.md`). The runner has its own page in the Workflows section
([#122](https://github.com/CosmArea/AREA/pull/122)).

## Building blocks

| Piece | Role | Code |
|---|---|---|
| `Workflow` | Parses an `.awkfl` document, checks its structure, runs it | `server/src/workflows/workflow.py` |
| `WorkflowEvent` | A trigger (Action): `poll()` says if it fired, `fetch_content()` returns its data | `server/src/workflows/event.py` |
| `WorkflowReaction` | A REAction: `execute(input)` acts on a service and returns its output | `server/src/workflows/reaction.py` |
| `WORKFLOW_EVENTS`, `WORKFLOW_REACTIONS` | Registries from a type name (`timer.daily_at`) to its class | same files |
| `NodeRunner` | Runs one node and returns the id of the next one | `server/src/workflows/executor/` |
| Service packages | Each one registers its events and reactions through `load(events, reactions)` | `server/src/services/<service>/` |

Event and reaction configs are Pydantic models (`config_type()`), so a wrong parameter is rejected when
the workflow is loaded, not when it runs.

## Lifecycle of a run

1. **Load.** `Workflow.from_data()` parses the nodes, checks that ids are unique, that there is exactly one
   start node, and then the structural rules: every link exists, nothing points to the start node, no
   loop, branches never merge, at most one condition, and every event and reaction type is registered
   with a valid config ([#117](https://github.com/CosmArea/AREA/pull/117)). Any error raises
   `ParseError`: the workflow is refused. The API runs the same load on save, so a broken workflow is
   never stored ([#121](https://github.com/CosmArea/AREA/pull/121)).

2. **Poll.** Every `RUNNER_TICK_SECONDS`, the runner calls `poll_start()` on every enabled workflow that
   is not already running. It returns the workflow when its event fired, `None` otherwise. Events keep
   their own state between polls (for example, the Timer remembers its last run): the runner reloads a
   workflow only when it is saved again ([#122](https://github.com/CosmArea/AREA/pull/122)).

3. **Execute.** `execute()` starts at the start node, which calls `fetch_content()` and outputs the event
   data. Each node then receives the previous node's output as its input and returns the next node id.
   The run stops at an end node, or after 1024 nodes (a guard against loops).
4. **Record.** The runner writes a `runs` row before the first node (`running`) and closes it with
   `success` and the last output, or `failed` and the error.

```mermaid
flowchart LR
    start(("start<br>fetch_content()")):::control --> cond(("if<br>JSONata")):::control
    cond -->|true| transform{"transform<br>JSONata"}:::transform
    cond -->|false| fail(("end<br>success: false")):::control
    transform --> reaction("reaction<br>execute(input)"):::reaction
    reaction --> ok(("end<br>success: true")):::control

    classDef control fill:#ffc9c9,stroke:#1e1e1e,color:#1e1e1e
    classDef transform fill:#b2f2bb,stroke:#1e1e1e,color:#1e1e1e
    classDef reaction fill:#ffec99,stroke:#1e1e1e,color:#1e1e1e
```

## Data between nodes

- Every node's output is JSON and becomes the next node's input.
- `if` conditions and `transform` expressions are JSONata. They read the node input as `input`, and the
  workflow variables and secrets as `variables` and `secrets`.
- They are evaluated with the JSONata library,
  never with Python `eval`: user expressions are data, they cannot run server code.
- Example from the Timer end-to-end test: the start node outputs
  `{"fired_at": ..., "date": "2026-12-21", "time": "09:30", ...}`, an `if` checks
  `input.time < "12:00"`, and a transform builds `{"message": "Good morning, it is " & input.time}` for
  the reaction.
- Each event and reaction declares the keys it publishes. For the Timer: `fired_at`, `scheduled_at`,
  `interval_seconds` (every interval) and `fired_at`, `date`, `time`, `timezone` (daily).

## Triggers and deduplication

A trigger must not handle the same occurrence twice. Timers do it in memory:

- **Timer, every interval:** fires once per interval; ticks missed while the server was down fire once,
  not in a burst.
- **Timer, daily at HH:MM:** fires once per local day, at the first poll at or after the time.

The runner keeps each loaded workflow, and so its trigger state, from one tick to the next. Because this
state is in memory, it is lost on restart: timer triggers start counting again, which replays nothing.

Triggers that read a partner's events can be handed the same event again (Telegram, when the worker
stopped before saving its offset). They give each event a key, and the runner runs the workflow only if
it can claim that key in the database: see [Event deduplication](event-deduplication.md) (C5,
[#81](https://github.com/CosmArea/AREA/issues/81)).

## Failure semantics

What the engine does today, and the decisions still open. Open decisions are listed so they get made
once and applied everywhere, as the subject requires.

| Situation | Today | Decision to take |
|---|---|---|
| Invalid `.awkfl` (unknown node, bad config, broken `next`, loop, two conditions) | Refused at save: `400 Invalid workflow: <reason>` naming the node | Done ([#117](https://github.com/CosmArea/AREA/pull/117), [#121](https://github.com/CosmArea/AREA/pull/121)); show it next to the node in the builder |
| Reaction raises (API down, token expired) | The run is recorded `failed` with `ErrorType: message`; the next event runs again | Retries with backoff are ENG-RETRY ([#19](https://github.com/CosmArea/AREA/issues/19)) |
| Run longer than `RUNNER_RUN_TIMEOUT_SECONDS` | Recorded `failed` with `timed out after N seconds` | Done ([#122](https://github.com/CosmArea/AREA/pull/122)): the thread cannot be killed, so the workflow waits for it before its next run |
| Server killed during a run | Recorded `failed` at the next start ([#122](https://github.com/CosmArea/AREA/pull/122)) | Keep: not run again, its reactions may already have been sent |
| Trigger due while the workflow still runs | Not polled until the run ends | Keep: never two runs of one workflow at once |
| JSONata expression reads a key the previous node does not declare | Refused at save ([#127](https://github.com/CosmArea/AREA/pull/127)) | Done |
| JSONata expression reads a missing value known only at run time | JSONata returns nothing (`undefined`) | Treat as `null`; an `if` on a missing value takes the false branch |
| Run ends on `end` with `success: false` | Recorded `success`: the engine does not yet report which end node was reached | Record the run as `failed` (the branch was an expected failure) |
| More than 1024 nodes executed | Stops and returns the current data | Record as `failed` with a "node limit" error |
| `variables` and `secrets` in expressions | Not yet filled from `workflow.data` and `workflow.secrets` | Fill them when workflows are stored, secrets resolved from the subscriptions |
