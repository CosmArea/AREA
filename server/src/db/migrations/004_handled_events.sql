-- Event deduplication (C5, #81): each event starts its workflow once, even after a restart.
-- One row per workflow and event key. The primary key is the guard: when two pollers claim the
-- same event, only one insert succeeds, and only that one runs the workflow.
CREATE TABLE handled_events (
  workflow_id UUID        NOT NULL REFERENCES workflows(id) ON DELETE CASCADE,
  event_key   TEXT        NOT NULL,
  handled_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (workflow_id, event_key)
);

-- So the daily purge finds the old rows without reading the whole table.
CREATE INDEX handled_events_handled_at_idx ON handled_events (handled_at);
