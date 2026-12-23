-- Telegram (#54): the chat a user linked goes in subscriptions, as the access of the service.
INSERT INTO services (slug, name) VALUES ('telegram', 'Telegram') ON CONFLICT (slug) DO NOTHING;

-- The link a user is opening in Telegram. One per user: a new link replaces the previous one.
-- Only the hash of the token is stored, and using the link deletes the row.
CREATE TABLE telegram_link_tokens (
  user_id    UUID        PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  token_hash TEXT        NOT NULL UNIQUE,
  expires_at TIMESTAMPTZ NOT NULL
);

-- Workflows no longer name a chat: remove the one typed in those saved before.
UPDATE workflows
SET definition = jsonb_set(definition, '{nodes}', (
  SELECT jsonb_agg(
    CASE
      WHEN coalesce(node->>'event-type', node->>'reaction-type') LIKE 'telegram.%'
      THEN node #- '{config,chat_id}'
      ELSE node
    END
    ORDER BY position
  )
  FROM jsonb_array_elements(definition->'nodes') WITH ORDINALITY AS nodes (node, position)
))
WHERE jsonb_typeof(definition->'nodes') = 'array'
  AND jsonb_path_exists(definition, '$.nodes[*].config.chat_id');
