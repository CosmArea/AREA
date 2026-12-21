"""Service discovery: the services, Actions and REActions the clients can offer, read from the
registries that check workflows, so the clients never hard-code the catalogue."""

from typing import Any, Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field
from sqlalchemy import text

from src.oauth import providers
from src.services import SERVICES
from src.workflows.event import WORKFLOW_EVENTS, WorkflowEvent
from src.workflows.reaction import WORKFLOW_REACTIONS, WorkflowReaction
from src.db.session import engine


router = APIRouter(tags=["misc"])

# Raised when a field is removed or changes meaning; adding fields keeps the version.
VERSION = 1


class Health(BaseModel):
    status: Literal["ok"]


class NodeType(BaseModel):
    type: str = Field(description="What a workflow node names, e.g. github.issue_opened")
    name: str
    description: str
    config: dict[str, Any] = Field(description="JSON Schema of the node's config")
    published_keys: list[str] | None = Field(
        description="Keys the next node may read as input.<key>; null when only known at run time"
    )


class Service(BaseModel):
    slug: str
    name: str
    description: str
    color: str = Field(description="Hex color, readable behind white text")
    icon: str = Field(description="Material Design Icons name")
    oauth: bool = Field(description="The user connects it with GET /services/{slug}/connect")
    actions: list[NodeType]
    reactions: list[NodeType]


class About(BaseModel):
    version: int
    services: list[Service]


def node_type(type_: str, node: type[WorkflowEvent[Any] | WorkflowReaction[Any]]) -> NodeType:
    config = node.config_type()
    typed = isinstance(config, type) and issubclass(config, BaseModel)
    keys = node.published_keys()
    return NodeType(
        type=type_,
        name=node.name,
        description=node.description,
        config=config.model_json_schema() if typed else {"type": "object"},
        published_keys=sorted(keys) if keys is not None else None,
    )


def of_service(slug: str, registry: dict[str, Any]) -> list[NodeType]:
    return [
        node_type(name, node)
        for name, node in sorted(registry.items())
        if name.split(".")[0] == slug
    ]


@router.get("/health")
async def health() -> Health:
    async with engine.connect() as conn:
        await conn.execute(text("SELECT 1"))
    return Health(status="ok")

@router.get("/about.json")
async def about() -> About:
    """Every service with its Actions and REActions: names, config schemas and published keys."""
    return About(
        version=VERSION,
        services=[
            Service(
                slug=info.slug,
                name=info.name,
                description=info.description,
                color=info.color,
                icon=info.icon,
                oauth=info.slug in providers.KNOWN,
                actions=of_service(info.slug, WORKFLOW_EVENTS),
                reactions=of_service(info.slug, WORKFLOW_REACTIONS),
            )
            for info in SERVICES
        ],
    )
