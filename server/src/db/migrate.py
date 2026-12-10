"""Applique les fichiers de src/db/migrations/*.sql dans l'ordre, une seule fois chacun.
Lancé automatiquement au démarrage du conteneur backend (voir server/Dockerfile).
Usage manuel (depuis le dossier server/) :  python -m src.db.migrate
Nouvelle migration : ajouter NNN_description.sql, ne jamais modifier un fichier appliqué.
"""

import asyncio
from pathlib import Path

from sqlalchemy import text

from src.db.session import engine

MIGRATIONS = Path(__file__).parent / "migrations"


async def main() -> None:
    async with engine.begin() as conn:
        await conn.execute(
            text(
                "CREATE TABLE IF NOT EXISTS schema_migrations ("
                "name TEXT PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT now())"
            )
        )
        done = {row[0] for row in await conn.execute(text("SELECT name FROM schema_migrations"))}
        for f in sorted(MIGRATIONS.glob("*.sql")):
            if f.name in done:
                continue
            for statement in f.read_text().split(";"):
                if statement.strip():
                    await conn.execute(text(statement))
            await conn.execute(
                text("INSERT INTO schema_migrations (name) VALUES (:n)"), {"n": f.name}
            )
            print("applied", f.name)
    await engine.dispose()
    print("migrations OK")


if __name__ == "__main__":
    asyncio.run(main())
