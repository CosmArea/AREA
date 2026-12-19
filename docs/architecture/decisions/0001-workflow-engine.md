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

### B. A graph of typed nodes in a JSON document, run by our own engine (chosen)

A workflow is one `.awkfl` JSON document: `start`, `if` and `end` control nodes, `transform` nodes and
`reaction` nodes, linked by `next` (`next_true` and `next_false` for `if`). Conditions and transforms
are JSONata expressions over the previous node's output. Events and reactions are Python classes in
registries, each with a Pydantic config model.

- Matches the subject's model directly: any number of reactions, one condition, branches as links.
- One document is easy to validate, store as JSONB, export as a template and render as a diagram (the
  docs already draw `.awkfl` files as Mermaid).
- We write and maintain the engine and its validation ourselves.

### C. Embed an existing workflow engine (n8n, Node-RED, Temporal)

- Mature execution, retries and history for free.
- n8n and Node-RED are Node.js products with their own editor, accounts and credential store. That
  duplicates our server, and the subject wants the server to declare services and the web builder
  to be ours. Temporal is aimed at durable code-defined workflows: users would still need a format,
  and its cluster is heavy for a student deployment.
- The graded part (engine, validation, failure semantics) would be someone else's code, hard to
  defend as our architecture.

### D. Workflows as user code (Python or JavaScript snippets)

- The most powerful for users.
- The subject forbids evaluating user code, and running it safely would need a sandbox we cannot build
  in time. It also cannot be checked structurally at save or edited by a visual builder.

## Decision

Option B. The graph is the only workflow model: the database stores the `.awkfl` document, the web
builder produces it, and the engine loads it, validates it, polls its trigger and runs it node by node.

JSONata is the expression language for conditions and transforms instead of a template syntax such as
`{{ trigger.subject }}`, because a transform must reshape data (build an object, format a string,
pick a list item), which templates only do with ad hoc filters. JSONata is a query language over JSON
data: it reads the node input, the workflow variables and secrets, has no I/O and cannot reach Python.

## Consequences

Accepted:

- **We own the engine.** Its correctness is ours to prove: validation at load (PR #117), tests per rule,
  and documented failure semantics.
- **JSONata is user-written expressions.** It is data-only and side-effect free, which is how we read
  "never evaluates user code", but an expression can still be expensive. Evaluation needs a time limit,
  to add with the async runner.
- **Unknown keys are not yet checked.** Refusing references to keys an earlier node does not publish
  means parsing the JSONata expressions and every node declaring its published keys. Planned in #7.
- **The schema must change.** The `workflows` table must store the `.awkfl` document (JSONB) instead
  of one action and one reaction.
- **Each node type is a class in a registry**, which is the base for extensible connectors (ENG-EXT)
  and for `about.json`, generated from the registries.

## Under the rejected options

- **A (fixed rows):** a workflow would be "when X, do Y". The MVP condition and the 4-reaction demo would
  be impossible without a second model on top, so we would end up building B later anyway.
- **C (embedded engine):** our server would forward to an n8n or Node-RED instance, and the web builder
  would either embed their editor or translate to their format. Accounts, credentials and history
  would live in two places, and the defense would explain their engine rather than ours.
- **D (user code):** each workflow would be a script run in a sandbox. The builder would be a code
  editor, and nothing could be checked before the first run.
