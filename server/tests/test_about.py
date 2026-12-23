"""GET /about.json: the catalogue the clients build their lists from, read from the registries."""

from typing import Any

import pytest
from httpx import AsyncClient
from jsonschema import Draft202012Validator

from src.oauth import providers
from src.services import SERVICES
from src.workflows.event import WORKFLOW_EVENTS
from src.workflows.reaction import WORKFLOW_REACTIONS

pytestmark = pytest.mark.anyio


@pytest.fixture
async def about(client: AsyncClient) -> dict[str, Any]:
    response = await client.get("/about.json")
    assert response.status_code == 200
    return response.json()  # type: ignore[no-any-return]


def nodes(about: dict[str, Any], kind: str) -> dict[str, dict[str, Any]]:
    return {node["type"]: node for service in about["services"] for node in service[kind]}


async def test_lists_every_registered_type_once(about: dict[str, Any]) -> None:
    assert about["version"] == 1
    assert nodes(about, "actions").keys() == WORKFLOW_EVENTS.keys()
    assert nodes(about, "reactions").keys() == WORKFLOW_REACTIONS.keys()
    for service in about["services"]:
        for node in service["actions"] + service["reactions"]:
            assert node["type"].split(".")[0] == service["slug"]


async def test_every_type_is_described_for_the_user(about: dict[str, Any]) -> None:
    for type_, node in (nodes(about, "actions") | nodes(about, "reactions")).items():
        assert node["name"], type_
        assert node["description"], type_
        Draft202012Validator.check_schema(node["config"])


async def test_a_node_gives_its_config_schema_and_published_keys(about: dict[str, Any]) -> None:
    issue_opened = nodes(about, "actions")["github.issue_opened"]

    assert set(issue_opened["config"]["required"]) == {"owner", "repo"}
    assert issue_opened["published_keys"] == sorted(
        WORKFLOW_EVENTS["github.issue_opened"].published_keys() or []
    )
    assert nodes(about, "reactions")["builtin.logs.new_message"]["published_keys"] is None


async def test_oauth_services_are_flagged(about: dict[str, Any]) -> None:
    oauth = {service["slug"]: service["oauth"] for service in about["services"]}

    assert oauth["github"] is True
    assert oauth["timer"] is False


def contrast_with_white(color: str) -> float:
    def channel(value: int) -> float:
        c = value / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(int(color[i : i + 2], 16)) for i in (1, 3, 5))
    return 1.05 / (0.2126 * r + 0.7152 * g + 0.0722 * b + 0.05)


async def test_service_colors_are_readable_behind_white_text(about: dict[str, Any]) -> None:
    for service in about["services"]:
        assert service["icon"], service["slug"]
        assert contrast_with_white(service["color"]) >= 4.5, service["slug"]


def test_every_connection_is_declared_by_its_own_service() -> None:
    connections = {info.slug: info.connection for info in SERVICES if info.connection}
    assert all(connection.slug == slug for slug, connection in connections.items())
    assert set(providers.KNOWN) <= set(connections)
