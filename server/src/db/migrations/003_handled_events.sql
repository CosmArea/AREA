-- Déduplication des événements (C5) : chaque événement lance un workflow une seule fois.

-- Rempli au 1er poll du workflow. Avant, les événements vus sont notés sans être lancés.
ALTER TABLE workflows ADD COLUMN hooks_initialized_at TIMESTAMPTZ;

-- Événements déjà traités, par workflow. La clé primaire empêche de traiter deux fois le même.
CREATE TABLE handled_events (
  workflow_id UUID        NOT NULL REFERENCES workflows(id) ON DELETE CASCADE,
  event_key   TEXT        NOT NULL,
  handled_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (workflow_id, event_key)
);

-- Pour que la purge trouve vite les vieilles lignes.
CREATE INDEX handled_events_handled_at_idx ON handled_events (handled_at);
