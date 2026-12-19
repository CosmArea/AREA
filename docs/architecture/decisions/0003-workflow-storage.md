# ADR-0003: Store each workflow as one JSONB document

| Status | Date | Source |
|---|---|---|
| Accepted | 19 Dec 2026 | Migration `002_workflow_definition.sql`, PR #121, reviewed by Adrien |

## Why a record

The API, the runner, the builder and the future templates all read and write this shape. Changing it once
users have workflows means migrating their data.

## Context

- [ADR-0001](0001-workflow-engine.md) makes a workflow a graph of nodes in the `.awkfl` format.
- The first schema had one action and one reaction per row, which cannot hold that graph.
- The subject says that four reactions must not be a limit in the data model, and that a workflow is
  checked when it is saved.
- The engine always loads a workflow whole, and the builder always saves it whole.

## Options

### A. One JSONB column holding the `.awkfl` document (chosen)

- What is saved is exactly what the engine validated and runs.
- A new node type needs no migration.
- The database cannot check the content, nor link a node to a service with a foreign key.

### B. One table for the nodes and one for their links

- Foreign keys guarantee that each link points to a node, and SQL can search inside workflows.
- The rules that matter (no loop, no merge, one condition) still need the engine. Each save replaces many
  rows, and each load rebuilds the document.

### C. Files on disk, with their path in the database

- The format is already a file format.
- A backup must then cover two places that can disagree, and deleting an account must delete files too.

## Decision

Option A. The `workflows` table keeps what the server filters on (`user_id`, `name`, `enabled`,
`updated_at`) as columns, and the graph in `definition JSONB`. The API loads the document in the engine
before writing it, so an invalid workflow is never stored.

## Evidence

- The test suite checks that a refused workflow is not saved, and that a refused replacement keeps the
  previous version.
- Reading and loading 1000 workflows takes 51 ms (measured on 19 Dec 2026, see
  [ADR-0002](0002-workflow-runner.md)), so rebuilding the graph from one document is not a bottleneck.

## Consequences

- **The engine is the only guard.** Every write must go through it. A document edited by hand in the
  database may no longer load: the runner skips it and logs why.
- **A stored document can become invalid** when a service is removed or its config changes. Such a change
  needs a data migration.
- **Questions such as "which workflows use Telegram?"** need a JSONB query, and an index if they become
  frequent.
- **Export is simple:** a template (ENG-TEMPLATES) is this document without its secrets.

## Under the rejected options

- **B:** the database would refuse a link to a missing node by itself, and an administrator could count
  the uses of a service with a join. Adding a node type with new fields would need a migration.
- **C:** users' workflows would be readable files, but two server containers would need a shared volume.
