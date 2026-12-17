# ADR-0001: Workflows as a node graph run by our own engine

| Status | Decided | Source |
|---|---|---|
| Accepted | 30 Nov 2026, implemented in December | "Workflows" and "Workflow File Format (.awkfl)" documents in Linear (Christophe), engine in PR #112 |

## Why a record

Every feature builds on this choice: the web builder edits this format, the hook scheduler runs it,
templates export it, run history records it, and retries, observability and AI nodes plug into it.
Changing it after the MVP means rewriting most of the server and the builder.

## Context

- The subject asks for more than one Action and one REAction: a workflow has a trigger node, reaction
  nodes and at most one condition node, which is not nested. Branches end and never merge. The final
  demo runs at least 4 reactions, and 4 must not be a limit in the data model.
- Nodes pass data to later nodes. A reference to a key that no earlier node publishes is refused at
  save. Substitution inserts data and never runs user code.
- Structural validity is checked at save, and workflows run with no client open.
- The team has 5 members and about 6 weeks, in Python (FastAPI) and PostgreSQL. Business logic stays
  on the server.

## Options

### A. Fixed rows: one Action and one REAction per workflow

The shape of the first database schema (`workflows` with `action_*` and `reaction_*` columns).

- Simplest to store, query and display.
- Fails the subject: no chain of reactions, no condition, and adding columns for "reaction 2, 3, 4"
  would make 4 a structural limit.
