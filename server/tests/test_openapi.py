import pytest
from httpx import AsyncClient, Request, Response

from tests.openapi_check import SpecMismatchError, check_response

pytestmark = pytest.mark.anyio

MVP_ERRORS = {
    ("post", "/auth/register"): {"201", "409", "422"},
    ("post", "/auth/confirm"): {"200", "400", "422"},
    ("post", "/auth/login"): {"200", "401", "403", "422"},
    ("get", "/health"): {"200"},
    ("post", "/workflows"): {"201", "400", "401", "422"},
    ("get", "/workflows"): {"200", "401"},
    ("get", "/workflows/{workflow_id}"): {"200", "401", "404", "422"},
    ("put", "/workflows/{workflow_id}"): {"200", "400", "401", "404", "422"},
    ("delete", "/workflows/{workflow_id}"): {"204", "401", "404", "422"},
    ("get", "/workflows/{workflow_id}/runs"): {"200", "401", "404", "422"},
    ("get", "/runs"): {"200", "401", "422"},
    ("get", "/about.json"): {"200"},
    ("get", "/services"): {"200", "401"},
    ("get", "/services/{service}/connect"): {"200", "401", "404", "422", "502"},
    ("get", "/services/{service}/callback"): {"200", "303", "400", "404", "422", "502"},
    ("get", "/auth/github"): {"200", "404"},
    ("delete", "/services/{service}"): {"204", "401", "404", "422"},
}


async def test_description_and_browsable_page_are_served(client: AsyncClient) -> None:
    spec = await client.get("/openapi.json")
    page = await client.get("/docs")

    assert spec.status_code == 200
    assert spec.json()["info"]["title"] == "AREA"
    assert page.status_code == 200
    assert "swagger" in page.text.lower()


async def test_mvp_endpoints_document_their_responses(client: AsyncClient) -> None:
    paths = (await client.get("/openapi.json")).json()["paths"]

    for (method, path), statuses in MVP_ERRORS.items():
        responses = paths[path][method]["responses"]
        assert set(responses) == statuses, (method, path)
        for status in statuses - {"204", "303"}:  # no body to describe
            assert "schema" in responses[status]["content"]["application/json"], (path, status)


def fake(method: str, path: str, status: int, body: object) -> Response:
    return Response(status, json=body, request=Request(method, f"http://test{path}"))


def test_check_rejects_an_undocumented_status() -> None:
    with pytest.raises(SpecMismatchError, match="answered 500"):
        check_response(fake("POST", "/auth/login", 500, {"detail": "boom"}))


def test_check_rejects_a_body_that_breaks_the_schema() -> None:
    with pytest.raises(SpecMismatchError, match="body"):
        check_response(fake("POST", "/auth/login", 401, {"error": "nope"}))


def test_check_rejects_an_undocumented_endpoint() -> None:
    with pytest.raises(SpecMismatchError, match="not in the OpenAPI description"):
        check_response(fake("GET", "/nope", 200, {}))


def test_check_accepts_a_documented_response() -> None:
    check_response(fake("POST", "/auth/login", 403, {"detail": "Account not confirmed"}))
