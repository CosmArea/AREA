-- A workflow is an .awkfl node graph (ADR-0001), stored as one JSONB document,
-- instead of a single action and a single reaction.
-- Workflows saved before this migration get an empty definition: none exist outside tests.
ALTER TABLE workflows
  DROP COLUMN action_service_id,
  DROP COLUMN action_type,
  DROP COLUMN action_params,
  DROP COLUMN reaction_service_id,
  DROP COLUMN reaction_type,
  DROP COLUMN reaction_params,
  ADD COLUMN definition JSONB NOT NULL DEFAULT '{}',
  ADD COLUMN updated_at TIMESTAMPTZ NOT NULL DEFAULT now();

ALTER TABLE workflows ALTER COLUMN definition DROP DEFAULT;
