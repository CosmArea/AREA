# ADR-0001: Workflows as a node graph run by our own engine

| Status | Decided | Source |
|---|---|---|
| Accepted | 30 Nov 2026, implemented in December | "Workflows" and "Workflow File Format (.awkfl)" documents in Linear (Christophe), engine in PR #112 |

## Why a record

Every feature builds on this choice: the web builder edits this format, the hook scheduler runs it,
templates export it, run history records it, and retries, observability and AI nodes plug into it.
Changing it after the MVP means rewriting most of the server and the builder.
