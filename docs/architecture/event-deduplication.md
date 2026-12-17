# Event deduplication

A hook polls a service and gets back its recent events, old and new mixed. Each event must start its
workflow **once**, even after a server restart, two polls running at the same time, or a retry.

The code is in `server/src/hooks/dedup.py`, the table in `server/src/db/migrations/003_handled_events.sql`.

## Event identity

Each Action gives every event a stable text **key**:

- the service's own event id when it has one (e.g. a Telegram `update_id`, a GitHub delivery id);
- otherwise `hash_event_key(fields)`: a SHA-256 of the fields that make the event unique. The fields are
  sorted first, so the same event always gives the same key.

## Storage

The keys already handled are stored in `handled_events`, one row per workflow and key. Its primary key
`(workflow_id, event_key)` is the real guard: if two workers insert the same key, only one succeeds, and only
that one starts the workflow.

After each poll, the hook calls `claim_events(session, workflow_id, keys)`. It returns only the keys never
seen before for this workflow.

```mermaid
flowchart LR
    poll("Hook polls the service") --> keys("One key per event")
    keys --> claim("claim_events")
    claim -->|new key| run("Start the workflow")
    claim -->|key already stored| skip("Ignore")
```

## First poll

The events a hook sees on its first poll existed before the workflow was created. They are stored, but
none starts the workflow. The column `workflows.hooks_initialized_at` records that the first poll is done.

## Retention

Keys are kept **30 days** (`RETENTION` in `dedup.py`), then `purge_handled_events` deletes them. The
retention must stay longer than the oldest event a service can still return when polled, otherwise that
event would look new again once purged.
