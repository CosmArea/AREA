# AREA

Automation platform inspired by IFTTT and Zapier: an application server, a web client and a mobile client.

[![CI](https://github.com/CosmArea/AREA/actions/workflows/ci.yml/badge.svg)](https://github.com/CosmArea/AREA/actions/workflows/ci.yml)
[![Documentation](https://github.com/CosmArea/AREA/actions/workflows/docs.yml/badge.svg)](https://github.com/CosmArea/AREA/actions/workflows/docs.yml)

## Repository layout

| Folder | Content |
| -- | -- |
| [`server/`](server/) | Application server: Python, FastAPI, SQLAlchemy (async) on PostgreSQL |
| [`website/`](website/) | Web client: React, TypeScript, Vite |
| [`mobile/`](mobile/) | Mobile client: React Native with Expo, built as an Android APK |
| [`docs/`](docs/) | Documentation site sources |

## Run the stack

Prerequisites: Docker with Docker Compose v2.

1. Create your local configuration from the example, then set `PG_PASSWORD`:

   ```bash
   cp .env.example .env
   ```

2. Build and start everything:

   ```bash
   docker compose up --build
   ```

   The first build takes several minutes, because the Android APK is compiled inside a container.
   Give Docker at least **12 GB of memory** (*Docker Desktop → Settings → Resources*). On a Mac with
   Apple Silicon, the APK is built under amd64 emulation, which is slower (about 15 minutes).

### What you get

| Service | Address or artifact | Content |
| -- | -- | -- |
| Server | <http://localhost:8000> | HTTP API |
| | <http://localhost:8000/docs> | OpenAPI interface (Swagger UI), generated from the code |
| | <http://localhost:8000/openapi.json> | OpenAPI description |
| | <http://localhost:8000/health> | Health check: `{"status": "ok"}` when the server reaches the database |
| Web client | <http://localhost:5173> | Web application |
| Mobile client | `artifacts/area.apk` | Android APK, copied there by the `mobile-build` service when its build ends |
| Database | `localhost:5432` | PostgreSQL 16, data kept in the `postgres_data` volume |

To install the APK on a device or emulator connected with USB debugging:

```bash
adb install artifacts/area.apk
```

The APK is built for `arm64-v8a` (phones, emulators on Apple Silicon) and `x86_64` (emulators on
x86_64 machines, e.g. Android Studio on Linux). To build faster, keep only the architecture you test on
with `ANDROID_ABIS` in your `.env`, and raise `GRADLE_WORKERS` on a native Linux build: `.env.example`
gives the values for each setup.

If the build runs out of memory, lower the parallel Gradle workers, e.g. `GRADLE_WORKERS=2`.

### Useful commands

| Command | Effect |
| -- | -- |
| `docker compose up --build -d` | Start in the background |
| `docker compose logs -f backend` | Follow the logs of one service (`backend`, `web`, `postgres`, `mobile-build`) |
| `docker compose up --build web` | Rebuild and restart only one service and its dependencies |
| `docker compose down` | Stop the stack and keep the data |
| `docker compose down -v` | Stop the stack and delete the database volume |

## Lint and format

The CI checks every pull request with these tools, only for the parts it changes. Run them before
pushing; with VS Code, open the repository and install the recommended extensions to get the same
checks on save (`.vscode/`).

| Part | Lint | Format | Types |
| -- | -- | -- | -- |
| `server/` | Ruff | Ruff | mypy (strict) |
| `website/`, `mobile/` | ESLint (shared `eslint.config.js`) | Prettier (shared `.prettierrc.json`) | `tsc` |

Server, from `server/` (Python 3.14):

```bash
pip install -r requirements-dev.txt
ruff check . && ruff format --check . && mypy src tests
```

Fix what can be fixed automatically with `ruff check --fix .` and `ruff format .`.

Clients: install the shared tools once at the root, and the client itself (Node 24):

```bash
npm install
npm run lint && npm run format:check
cd website && npm install && npm run typecheck
cd mobile && npm install && npm run typecheck
```

Fix what can be fixed automatically with `npm run lint:fix` and `npm run format` at the root.

## Tests

The CI runs the tests of the parts a pull request changes, then checks that the stack builds and
answers (`docker compose up`, `/health`, web client page). The Android APK is built in CI only when
`mobile/` changes; the build artifact `area-apk` of the run holds it for 7 days.

| Part | Runner | Tests in |
| -- | -- | -- |
| `server/` | pytest | `server/tests/` |
| `website/` | Vitest + Testing Library | `website/src/**/*.test.tsx` |
| `mobile/` | Jest (`jest-expo`) + Testing Library | `mobile/src/__tests__/` (not in `src/app/`, where every file is a route) |

Server, from `server/`: the tests use a real PostgreSQL, configured by the `PG_*` variables.

```bash
docker compose up -d postgres
set -a && . ../.env && set +a && PG_HOST=localhost pytest
```

Clients, from `website/` or `mobile/`:

```bash
npm test
```

## Contributing

Read [`CONTRIBUTING.md`](CONTRIBUTING.md): roles, issues, branches, commits and the review rules.

## Documentation

The technical documentation is published at <https://cosmarea.github.io/AREA/>. Its sources are in
[`docs/`](docs/), and [Writing documentation](docs/contributing/documentation.md) explains how to edit
and preview it.
