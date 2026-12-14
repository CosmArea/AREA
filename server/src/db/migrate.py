"""Applique les fichiers de src/db/migrations/*.sql dans l'ordre, une seule fois chacun.
Lancé automatiquement au démarrage du conteneur backend (voir server/Dockerfile).
Usage manuel (depuis le dossier server/) :  python -m src.db.migrate
Nouvelle migration : ajouter NNN_description.sql, ne jamais modifier un fichier appliqué.
"""

import asyncio
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from src.db.session import engine

MIGRATIONS = Path(__file__).parent / "migrations"


def read_migrations(directory: Path) -> list[tuple[str, str]]:
    """Renvoie (nom, SQL) de chaque fichier .sql du dossier, dans l'ordre des noms."""
    return [(f.name, f.read_text()) for f in sorted(directory.glob("*.sql"))]


async def apply_migrations(conn: AsyncConnection, directory: Path = MIGRATIONS) -> list[str]:
    """Applique les migrations pas encore appliquées et renvoie leurs noms."""
    await conn.execute(
        text(
            "CREATE TABLE IF NOT EXISTS schema_migrations ("
            "name TEXT PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT now())"
        )
    )
    done = {row[0] for row in await conn.execute(text("SELECT name FROM schema_migrations"))}
    # Le fichier est envoyé en entier à asyncpg, qui accepte plusieurs requêtes en un appel :
    # pas de découpage à la main sur ";", qui casserait les corps de fonction ou les chaînes.
    raw = (await conn.get_raw_connection()).driver_connection
    if raw is None:
        raise RuntimeError("no asyncpg connection")
    applied = []
    for name, sql in await asyncio.to_thread(read_migrations, directory):
        if name in done:
            continue
        await raw.execute(sql)
        await conn.execute(text("INSERT INTO schema_migrations (name) VALUES (:n)"), {"n": name})
        applied.append(name)
    return applied


async def main() -> None:
    async with engine.begin() as conn:
        for name in await apply_migrations(conn):
            print("applied", name)
    await engine.dispose()
    print("migrations OK")


if __name__ == "__main__":
    asyncio.run(main())
