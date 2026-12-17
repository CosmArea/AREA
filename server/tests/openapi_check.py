"""Checks a response against the served OpenAPI description.

The test client runs it on every response, so each endpoint test is also a conformance test:
a status code the description does not list, or a body that does not match its schema, fails.
"""

import re
from typing import Any

from httpx import Response
from jsonschema import Draft202012Validator

from src.api.main import app

# The description and its browsable pages are not part of the API they describe.
DOC_PATHS = {app.openapi_url, app.docs_url, app.redoc_url, app.swagger_ui_oauth2_redirect_url}


class SpecMismatchError(AssertionError):
    pass


def find_operation(spec: dict[str, Any], method: str, path: str) -> dict[str, Any]:
    for template, operations in spec["paths"].items():
        pattern = "^" + re.sub(r"\{[^/]+\}", "[^/]+", template) + "$"
        if re.match(pattern, path) and method in operations:
            return operations[method]  # type: ignore[no-any-return]
    raise SpecMismatchError(f"{method.upper()} {path} is not in the OpenAPI description")


def check_response(response: Response) -> None:
    spec = app.openapi()
    method, path = response.request.method.lower(), response.request.url.path
    if path in DOC_PATHS:
        return
    operation = find_operation(spec, method, path)
    documented = operation["responses"].get(str(response.status_code))
    if documented is None:
        raise SpecMismatchError(
            f"{method.upper()} {path} answered {response.status_code}, "
            f"documented: {sorted(operation['responses'])}"
        )
    schema = documented.get("content", {}).get("application/json", {}).get("schema")
    if schema is None:
        return
    validator = Draft202012Validator({**schema, "components": spec.get("components", {})})
    errors = [error.message for error in validator.iter_errors(response.json())]
    if errors:
        raise SpecMismatchError(f"{method.upper()} {path} {response.status_code} body: {errors}")
