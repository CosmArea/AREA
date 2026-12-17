"""Déduplication des événements : chaque événement lance un workflow une seule fois.

Les clés déjà traitées sont gardées en base (table handled_events), donc un redémarrage
ou deux polls en même temps ne relancent rien.
"""

import hashlib
import json
import uuid
from collections.abc import Mapping, Sequence
from datetime import timedelta

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

# Durée de conservation d'une clé. Doit dépasser l'âge du plus vieil événement qu'un service
# peut encore renvoyer, sinon il redeviendrait "nouveau".
RETENTION = timedelta(days=30)


def hash_event_key(fields: Mapping[str, object]) -> str:
    """Clé d'un événement sans id, à partir des champs qui le rendent unique."""
    canonical = json.dumps(fields, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode()).hexdigest()


async def claim_events(
    session: AsyncSession, workflow_id: uuid.UUID, keys: Sequence[str]
) -> list[str]:
    """Enregistre les clés d'un poll et renvoie celles jamais vues (au 1er poll : aucune)."""
    keys = list(dict.fromkeys(keys))  # retire les doublons, garde l'ordre

    # FOR UPDATE : deux polls du même workflow passent l'un après l'autre.
    workflow = (
        await session.execute(
            text("SELECT hooks_initialized_at FROM workflows WHERE id = :id FOR UPDATE"),
            {"id": workflow_id},
        )
    ).first()
    if workflow is None:  # workflow supprimé entre-temps
        await session.rollback()
        return []

    # 1er poll : les événements existaient avant le workflow, on les note sans les lancer.
    first_poll = workflow.hooks_initialized_at is None
    if first_poll:
        await session.execute(
            text("UPDATE workflows SET hooks_initialized_at = now() WHERE id = :id"),
            {"id": workflow_id},
        )

    # La clé primaire ignore les clés déjà vues ; RETURNING renvoie seulement les nouvelles.
    inserted = await session.scalars(
        text(
            "INSERT INTO handled_events (workflow_id, event_key) "
            "SELECT :id, unnest(CAST(:keys AS TEXT[])) "
            "ON CONFLICT DO NOTHING RETURNING event_key"
        ),
        {"id": workflow_id, "keys": keys},
    )
    new_keys = set(inserted)
    await session.commit()

    if first_poll:
        return []
    return [key for key in keys if key in new_keys]


async def purge_handled_events(session: AsyncSession, retention: timedelta = RETENTION) -> int:
    """Supprime les clés plus vieilles que la rétention, renvoie leur nombre."""
    deleted = await session.scalar(
        text(
            "WITH deleted AS (DELETE FROM handled_events "
            "WHERE handled_at < now() - CAST(:retention AS INTERVAL) RETURNING 1) "
            "SELECT count(*) FROM deleted"
        ),
        {"retention": retention},
    )
    await session.commit()
    return int(deleted or 0)
