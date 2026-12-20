# Architecture decision records

An architecture decision record (ADR) keeps the reasons behind a choice that shapes the product and
would be costly to reverse. It answers, months later, "why is it built this way, and what else did we
consider?".

## When to write one

Write a record when a choice:

- is hard or expensive to undo (data model, file format, a component every feature builds on),
- had real alternatives that the team weighed,
- or will be questioned at a defense.

Technology selections (front end, back end, persistence) already have their own pages under
Architecture.

## Format

Each record is one file, `NNNN-short-title.md`, numbered in order, with these sections:

| Section | Content |
|---|---|
| Status table | `Proposed`, `Accepted`, `Superseded by ADR-NNNN` or `Rejected`, with the date and where it was decided |
| Why a record | What makes this choice significant |
| Context | The need and the constraints, including the subject's rules |
| Options | The real alternatives, each judged for this project, not in general |
| Decision | What we chose and why |
| Consequences | What we accept, good and bad, and the follow-up work |
| Under the rejected options | How the product would look with each rejected option |

A superseded record is never deleted: its status points to the record that replaces it.

## Records

| ADR | Title | Status |
|---|---|---|
| [ADR-0001](0001-workflow-engine.md) | Workflows as a node graph run by our own engine | Accepted |
| [ADR-0002](0002-workflow-runner.md) | Run workflows in a loop inside the server process | Proposed |
| [ADR-0003](0003-workflow-storage.md) | Store each workflow as one JSONB document | Accepted |
