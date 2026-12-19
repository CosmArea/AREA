# ADR-0003: Store each workflow as one JSONB document

| Status | Date | Source |
|---|---|---|
| Accepted | 19 Dec 2026 | Migration `002_workflow_definition.sql`, PR #121, reviewed by Adrien |

## Why a record

The API, the runner, the builder and the future templates all read and write this shape. Changing it once
users have workflows means migrating their data.
