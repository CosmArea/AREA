# Event deduplication

A trigger can be handed the same event twice: Telegram delivers a message again when the worker stopped
before saving its offset, a service that lists issues returns the same ones at every poll. Each event must
start its workflow **once**, even after a server restart or with two runners polling at the same time.

The code is in `server/src/runner/dedup.py` and `server/src/runner/loop.py`, the table in
`server/src/db/migrations/004_handled_events.sql`.

## Event identity

Each Action that can see an event twice gives it a stable text **key**, from `WorkflowEvent.event_key()`:

- the service's own id when it has one: Telegram uses `chat_id:message_id`;
- otherwise `hash_event_key(fields)`: a SHA-256 of the fields that make the event unique. The fields are
  sorted first, so the same event always gives the same key.

An Action whose events cannot happen twice returns `None`, the default: nothing is stored. That is the
case of the Timer (one tick per interval or per day) and of the Open-Meteo threshold (one event per
crossing).

| Action | Key |
|---|---|
| Telegram, message received | `chat_id:message_id` |
| GitHub, issue opened | `owner/repo#number` |
| Timer, every interval / daily at | None |
| Open-Meteo, temperature threshold | None |

## Storage

Handled keys are stored in `handled_events`, one row per workflow and key. Its primary key
`(workflow_id, event_key)` is the real guard: when two runners claim the same key, only one insert
succeeds, and only that one runs the workflow. The same key in two workflows is two events.

When a trigger fires, the runner calls `claim_event(workflow_id, key)` before starting the run:

```mermaid
flowchart LR
    poll("poll() returns True") --> key("event_key()")
    key -->|None| run("Run the workflow")
    key -->|a key| claim("claim_event")
    claim -->|new key| run
    claim -->|already stored| skip("Skip, log it")
    claim -->|database error| skip
```

If the claim itself fails, the event is skipped: a missed event is better than one handled twice, since
its reactions (a message sent, a file created) cannot be taken back.

## Events that existed before the workflow

They are not run. Each trigger only reports what happens after it starts listening: Telegram subscribes to
the messages received from then on, the threshold's first reading only tells on which side the
temperature is, and timers start counting when the workflow is loaded. A trigger that lists a partner's
items must do the same: remember what it sees at its first poll, and fire only for what comes after.

## Retention

Keys are kept **30 days** (`RETENTION` in `dedup.py`). The runner deletes older ones once a day
(`purge_handled_events`), so the table does not grow forever. The retention must stay longer than the
oldest event a service can still hand back, otherwise that event would look new again once purged.
