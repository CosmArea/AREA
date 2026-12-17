# Workflow execution

| Status | Version | Owner |
|---|---|---|
| Draft for the MVP | 17 Dec 2026 | Omar ([#45](https://github.com/CosmArea/AREA/issues/45)) |

This page explains how a workflow runs on the server. The node types and the file format are in the
Workflows section; how to add an event or a reaction type is in the engine guide
(`docs/workflows/workflow-engine.md`, in [#112](https://github.com/CosmArea/AREA/pull/112)).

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
