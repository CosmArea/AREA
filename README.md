# AREA

Automation platform inspired by IFTTT and Zapier: an application server, a web client and a mobile client.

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

## Contributing

Read [`CONTRIBUTING.md`](CONTRIBUTING.md): roles, issues, branches, commits and the review rules.

## Documentation

The technical documentation is published at <https://cosmarea.github.io/AREA/>. Its sources are in
[`docs/`](docs/), and [Writing documentation](docs/contributing/documentation.md) explains how to edit
and preview it.
