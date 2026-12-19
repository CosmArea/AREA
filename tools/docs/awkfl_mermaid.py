#!/usr/bin/env python3
"""Render AREA workflow files (.awkfl) as Mermaid flowcharts.

The module has two uses:

* a command line tool, to check workflow files and print their diagram:

      python tools/docs/awkfl_mermaid.py docs/examples/notify-on-status.awkfl
      python tools/docs/awkfl_mermaid.py --check docs/examples/*.awkfl

* a pymdownx.superfences custom fence, so that an ```awkfl block in the
  documentation is rendered as a diagram (see mkdocs.yml).

The checks follow the specification in docs/workflows/awkfl-specification.md.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

NODE_TYPES = ("control", "transform", "reaction")
CONTROL_TYPES = ("start", "end", "if")

# Same colors as the node types legend in docs/workflows/index.md.
CLASS_DEFS = (
    "classDef control fill:#ffc9c9,stroke:#1e1e1e,color:#1e1e1e",
    "classDef transform fill:#b2f2bb,stroke:#1e1e1e,color:#1e1e1e",
    "classDef reaction fill:#ffec99,stroke:#1e1e1e,color:#1e1e1e",
    "classDef failure fill:#ffc9c9,stroke:#c92a2a,stroke-width:3px,color:#1e1e1e",
)

MAX_CONDITION_LENGTH = 40


class WorkflowError(ValueError):
    """Raised when a workflow does not follow the .awkfl specification."""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__(
            "invalid .awkfl workflow:\n" + "\n".join(f"- {e}" for e in errors)
        )


def parse(text: str) -> dict[str, Any]:
    """Parse the JSON content of a .awkfl file."""
    try:
        workflow = json.loads(text)
    except json.JSONDecodeError as exc:
        raise WorkflowError([f"not valid JSON: {exc}"]) from exc
    if not isinstance(workflow, dict):
        raise WorkflowError(["the top level must be a JSON object"])
    return workflow


def _is_str(value: Any) -> bool:
    return isinstance(value, str) and value != ""


def _check_workflow_section(workflow: dict[str, Any], errors: list[str]) -> None:
    section = workflow.get("workflow", {})
    if not isinstance(section, dict):
        errors.append('"workflow" must be an object')
        return
    data = section.get("data", {})
    if not isinstance(data, dict):
        errors.append('"workflow.data" must be an object')
    secrets = section.get("secrets", {})
    if not isinstance(secrets, dict):
        errors.append('"workflow.secrets" must be an object')
    else:
        for name, path in secrets.items():
            if not _is_str(path):
                errors.append(f'secret "{name}" must be a path string')


def _next_fields(node: dict[str, Any]) -> list[str]:
    """Names of the fields of a node that point to another node."""
    if node.get("type") == "control" and node.get("control") == "if":
        return ["next_true", "next_false"]
    if node.get("type") == "control" and node.get("control") == "end":
        return []
    return ["next"]


def _check_node(node: dict[str, Any], label: str, errors: list[str]) -> None:
    node_type = node.get("type")
    if node_type not in NODE_TYPES:
        errors.append(f'{label}: "type" must be one of {", ".join(NODE_TYPES)}')
        return

    if node_type == "control":
        control = node.get("control")
        if control not in CONTROL_TYPES:
            errors.append(
                f'{label}: "control" must be one of {", ".join(CONTROL_TYPES)}'
            )
            return
        if control == "end":
            if "next" in node:
                errors.append(f'{label}: an end node cannot have a "next" node')
            if "success" in node and not isinstance(node["success"], bool):
                errors.append(f'{label}: "success" must be a boolean')
        if control == "if" and not _is_str(node.get("condition")):
            errors.append(f'{label}: "condition" is required')
    elif node_type == "transform":
        if not _is_str(node.get("transform")):
            errors.append(f'{label}: "transform" is required')
    elif node_type == "reaction":
        if not _is_str(node.get("reaction-type")):
            errors.append(f'{label}: "reaction-type" is required')
        if "config" in node and not isinstance(node["config"], dict):
            errors.append(f'{label}: "config" must be an object')

    for field in _next_fields(node):
        if not _is_str(node.get(field)):
            errors.append(f'{label}: "{field}" is required')


def validate(workflow: dict[str, Any]) -> list[str]:
    """Return the list of specification errors of a workflow (empty if valid)."""
    errors: list[str] = []
    _check_workflow_section(workflow, errors)

    nodes = workflow.get("nodes")
    if not isinstance(nodes, list) or not nodes:
        errors.append('"nodes" must be a non-empty list')
        return errors

    ids: set[str] = set()
    starts: list[str] = []
    ends = 0
    for index, node in enumerate(nodes):
        if not isinstance(node, dict):
            errors.append(f"node #{index}: must be an object")
            continue
        node_id = node.get("id")
        if not _is_str(node_id):
            errors.append(f'node #{index}: "id" is required')
            continue
        if node_id in ids:
            errors.append(f'node "{node_id}": the id is used more than once')
        ids.add(node_id)
        _check_node(node, f'node "{node_id}"', errors)
        if node.get("type") == "control" and node.get("control") == "start":
            starts.append(node_id)
        if node.get("type") == "control" and node.get("control") == "end":
            ends += 1

    if len(starts) != 1:
        errors.append(f"a workflow needs exactly one start node, found {len(starts)}")
    if ends == 0:
        errors.append("a workflow needs at least one end node")

    for node in nodes:
        if not isinstance(node, dict) or not _is_str(node.get("id")):
            continue
        for field in _next_fields(node):
            target = node.get(field)
            if not _is_str(target):
                continue
            if target not in ids:
                errors.append(
                    f'node "{node["id"]}": "{field}" points to unknown node "{target}"'
                )
            elif target in starts:
                errors.append(
                    f'node "{node["id"]}": "{field}" cannot point to the start node'
                )
    return errors


def _escape(text: str) -> str:
    """Escape text for a quoted Mermaid label (Mermaid entity codes)."""
    replacements = {"#": "#35;", '"': "#34;", "<": "#60;", ">": "#62;"}
    return "".join(replacements.get(char, char) for char in text)


def _shorten(text: str) -> str:
    if len(text) <= MAX_CONDITION_LENGTH:
        return text
    return text[: MAX_CONDITION_LENGTH - 1] + "…"


def _node_line(key: str, node: dict[str, Any]) -> tuple[str, str]:
    """Return the Mermaid declaration of a node and its class."""
    node_id = _escape(node["id"])
    node_type = node["type"]
    if node_type == "control":
        control = node["control"]
        if control == "if":
            condition = _escape(_shorten(node["condition"]))
            label = f"{node_id}<br/><code>{condition}</code>"
        elif node["id"] == control:
            label = node_id
        else:
            label = f"{node_id}<br/><i>{control}</i>"
        css_class = (
            "failure"
            if control == "end" and node.get("success") is False
            else "control"
        )
        return f'{key}(("{label}"))', css_class
    if node_type == "transform":
        return f'{key}{{"{node_id}"}}', "transform"
    reaction_type = _escape(node["reaction-type"])
    return f'{key}("{node_id}<br/><i>{reaction_type}</i>")', "reaction"


def to_mermaid(workflow: dict[str, Any], direction: str = "LR") -> str:
    """Convert a valid workflow into the source of a Mermaid flowchart.

    Raises WorkflowError if the workflow does not follow the specification.
    """
    errors = validate(workflow)
    if errors:
        raise WorkflowError(errors)

    nodes = workflow["nodes"]
    # Mermaid keys are generated, so node ids such as "end" (a Mermaid
    # keyword) or ids with special characters cannot break the diagram.
    keys = {node["id"]: f"n{index}" for index, node in enumerate(nodes)}

    lines = [f"flowchart {direction}"]
    classes: dict[str, list[str]] = {}
    for node in nodes:
        key = keys[node["id"]]
        declaration, css_class = _node_line(key, node)
        lines.append(f"    {declaration}")
        classes.setdefault(css_class, []).append(key)

    for node in nodes:
        key = keys[node["id"]]
        if node["type"] == "control" and node["control"] == "if":
            lines.append(f'    {key} -->|"true"| {keys[node["next_true"]]}')
            lines.append(f'    {key} -->|"false"| {keys[node["next_false"]]}')
        elif "next" in node:
            lines.append(f"    {key} --> {keys[node['next']]}")

    for css_class, members in classes.items():
        lines.append(f"    class {','.join(members)} {css_class}")
    lines.extend(f"    {class_def}" for class_def in CLASS_DEFS)
    return "\n".join(lines) + "\n"


def fence_awkfl(source, language, class_name, options, md, **kwargs):
    """pymdownx.superfences formatter: render an ```awkfl block as Mermaid.

    An invalid workflow makes the build fail instead of publishing a broken
    diagram. superfences silently turns most exceptions into plain text, so
    the error is raised as a SuperFencesException, which it lets through.
    """
    from pymdownx.superfences import SuperFencesException, fence_code_format

    try:
        mermaid = to_mermaid(parse(source))
    except WorkflowError as exc:
        raise SuperFencesException(str(exc)) from exc
    return fence_code_format(mermaid, "mermaid", "mermaid", options, md, **kwargs)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("files", nargs="+", type=Path, help=".awkfl files to read")
    parser.add_argument(
        "--check", action="store_true", help="only validate, print no diagram"
    )
    parser.add_argument("--direction", default="LR", choices=("LR", "RL", "TB", "BT"))
    args = parser.parse_args(argv)

    failed = False
    for path in args.files:
        try:
            diagram = to_mermaid(
                parse(path.read_text(encoding="utf-8")), args.direction
            )
        except (OSError, WorkflowError) as exc:
            failed = True
            print(f"{path}: {exc}", file=sys.stderr)
            continue
        if args.check:
            print(f"{path}: OK")
        else:
            print(diagram, end="")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
