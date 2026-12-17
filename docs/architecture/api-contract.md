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

## Rules for a new endpoint

1. Type the success response: return a Pydantic model, never a bare `dict`.
2. List every error the route raises in `responses`, with `error(...)` from
   `server/src/api/schemas.py`. Errors share one body shape: `{"detail": "..."}`.
3. Validation errors (`422`) are listed by FastAPI on its own for routes that take a body.

## How the description is checked

The test client (`server/tests/conftest.py`) checks every response against the served description,
with `server/tests/openapi_check.py`. A test fails when:

- the endpoint is not in the description;
- the status code is not listed for that endpoint;
- the body does not match the listed schema (JSON Schema validation).

So every endpoint test is also a conformance test: a route that raises an undocumented error, or
returns a body that differs from its model, fails in CI. `server/tests/test_openapi.py` also checks
that the description and the browsable page are served, and which responses each MVP endpoint lists.
