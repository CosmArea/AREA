# Persistence model

| Status | Version | Owner |
|---|---|---|
| Draft for the MVP | 17 Dec 2026 | Omar ([#45](https://github.com/CosmArea/AREA/issues/45)) |

All state lives in one PostgreSQL 16 database (see the persistence selection page for why). The schema
is plain SQL in `server/src/db/migrations/`, applied in file order by `server/src/db/migrate.py` when
the backend starts.
