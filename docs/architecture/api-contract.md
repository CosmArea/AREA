# API contract (OpenAPI)

The server's OpenAPI description is the contract between the server and the two clients, which are
built in parallel. FastAPI generates it from the route signatures, so there is no hand-written file
to keep in sync.

## Where to read it

With the stack running (`docker compose up`):

| What | URL |
| :--- | :--- |
| Machine-readable description | `http://localhost:8000/openapi.json` |
| Browsable interface (Swagger UI) | `http://localhost:8000/docs` |
