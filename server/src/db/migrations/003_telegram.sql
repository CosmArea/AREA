-- Telegram polling worker state: the next getUpdates offset (last update_id + 1).
-- One row only, so a restart resumes where the worker stopped.
CREATE TABLE telegram_state (
  id            SMALLINT PRIMARY KEY CHECK (id = 1),
  update_offset BIGINT   NOT NULL
);
