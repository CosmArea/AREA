"""Tests for awkfl_mermaid. Run with: python -m unittest discover -s tools/docs"""

import copy
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import awkfl_mermaid as am

EXAMPLES = Path(__file__).resolve().parents[2] / "docs" / "examples"

MINIMAL = {
    "nodes": [
        {"id": "start", "next": "notify", "type": "control", "control": "start"},
        {
            "id": "notify",
            "next": "end",
            "type": "reaction",
            "reaction-type": "discord.send_message",
            "config": {},
        },
        {"id": "end", "type": "control", "control": "end"},
    ]
}


def with_nodes(*extra):
    workflow = copy.deepcopy(MINIMAL)
    workflow["nodes"].extend(extra)
    return workflow


class ValidateTest(unittest.TestCase):
    def test_minimal_workflow_is_valid(self):
        self.assertEqual(am.validate(MINIMAL), [])

    def test_examples_are_valid(self):
        files = sorted(EXAMPLES.glob("*.awkfl"))
        self.assertTrue(files, "no example workflow found")
        for path in files:
            with self.subTest(path=path.name):
                workflow = am.parse(path.read_text(encoding="utf-8"))
                self.assertEqual(am.validate(workflow), [])

    def test_orphan_nodes_are_allowed(self):
        orphan = {
            "id": "orphan",
            "next": "end",
            "type": "transform",
            "transform": "$input",
        }
        self.assertEqual(am.validate(with_nodes(orphan)), [])

    def test_missing_nodes(self):
        self.assertIn('"nodes" must be a non-empty list', am.validate({}))

    def test_duplicate_ids(self):
        errors = am.validate(
            with_nodes({"id": "end", "type": "control", "control": "end"})
        )
        self.assertIn('node "end": the id is used more than once', errors)

    def test_exactly_one_start(self):
        second = {"id": "start2", "next": "end", "type": "control", "control": "start"}
        errors = am.validate(with_nodes(second))
        self.assertIn("a workflow needs exactly one start node, found 2", errors)

    def test_at_least_one_end(self):
        workflow = copy.deepcopy(MINIMAL)
        workflow["nodes"] = workflow["nodes"][:2]
        workflow["nodes"][1]["next"] = "start"
        errors = am.validate(workflow)
        self.assertIn("a workflow needs at least one end node", errors)
        self.assertIn('node "notify": "next" cannot point to the start node', errors)

    def test_unknown_next_node(self):
        workflow = copy.deepcopy(MINIMAL)
        workflow["nodes"][1]["next"] = "missing"
        self.assertIn(
            'node "notify": "next" points to unknown node "missing"',
            am.validate(workflow),
        )

    def test_if_needs_both_branches_and_a_condition(self):
        branch = {"id": "check", "type": "control", "control": "if", "next_true": "end"}
        errors = am.validate(with_nodes(branch))
        self.assertIn('node "check": "condition" is required', errors)
        self.assertIn('node "check": "next_false" is required', errors)

    def test_end_cannot_have_next(self):
        workflow = copy.deepcopy(MINIMAL)
        workflow["nodes"][2]["next"] = "notify"
        self.assertIn(
            'node "end": an end node cannot have a "next" node', am.validate(workflow)
        )

    def test_unknown_type(self):
        errors = am.validate(with_nodes({"id": "x", "next": "end", "type": "trigger"}))
        self.assertIn(
            'node "x": "type" must be one of control, transform, reaction', errors
        )

    def test_reaction_needs_a_type(self):
        workflow = copy.deepcopy(MINIMAL)
        del workflow["nodes"][1]["reaction-type"]
        self.assertIn(
            'node "notify": "reaction-type" is required', am.validate(workflow)
        )

    def test_secrets_must_be_paths(self):
        workflow = dict(copy.deepcopy(MINIMAL), workflow={"secrets": {"token": 42}})
        self.assertIn('secret "token" must be a path string', am.validate(workflow))


class ParseTest(unittest.TestCase):
    def test_invalid_json(self):
        with self.assertRaises(am.WorkflowError):
            am.parse("{ not json")

    def test_top_level_must_be_an_object(self):
        with self.assertRaises(am.WorkflowError):
            am.parse("[]")


class ToMermaidTest(unittest.TestCase):
    def test_generated_keys_avoid_mermaid_keywords(self):
        diagram = am.to_mermaid(MINIMAL)
        self.assertTrue(diagram.startswith("flowchart LR\n"))
        self.assertIn('n2(("end"))', diagram)
        self.assertIn("n0 --> n1", diagram)
        self.assertIn("n1 --> n2", diagram)

    def test_if_branches_are_labelled(self):
        workflow = copy.deepcopy(MINIMAL)
        workflow["nodes"][0]["next"] = "check"
        workflow["nodes"].append(
            {
                "id": "check",
                "type": "control",
                "control": "if",
                "condition": 'status = "ok"',
                "next_true": "notify",
                "next_false": "end",
            }
        )
        diagram = am.to_mermaid(workflow)
        self.assertIn('n3 -->|"true"| n1', diagram)
        self.assertIn('n3 -->|"false"| n2', diagram)
        self.assertIn("status = #34;ok#34;", diagram)

    def test_labels_are_escaped(self):
        workflow = copy.deepcopy(MINIMAL)
        workflow["nodes"][1]["reaction-type"] = 'a"b<c>#d'
        self.assertIn("a#34;b#60;c#62;#35;d", am.to_mermaid(workflow))

    def test_long_conditions_are_shortened(self):
        workflow = copy.deepcopy(MINIMAL)
        workflow["nodes"][0]["next"] = "check"
        workflow["nodes"].append(
            {
                "id": "check",
                "type": "control",
                "control": "if",
                "condition": "x" * 100,
                "next_true": "notify",
                "next_false": "end",
            }
        )
        diagram = am.to_mermaid(workflow)
        self.assertIn("x" * (am.MAX_CONDITION_LENGTH - 1) + "…", diagram)
        self.assertNotIn("x" * am.MAX_CONDITION_LENGTH, diagram)

    def test_failed_end_has_its_own_class(self):
        workflow = copy.deepcopy(MINIMAL)
        workflow["nodes"][2]["success"] = False
        self.assertIn("class n2 failure", am.to_mermaid(workflow))

    def test_invalid_workflow_raises(self):
        with self.assertRaises(am.WorkflowError) as context:
            am.to_mermaid({"nodes": []})
        self.assertIn('"nodes" must be a non-empty list', context.exception.errors)


try:
    import markdown
    from pymdownx.superfences import SuperFencesException
except ImportError:  # the documentation dependencies are not installed
    markdown = None


@unittest.skipIf(markdown is None, "pymdown-extensions is not installed")
class FenceTest(unittest.TestCase):
    def render(self, source):
        md = markdown.Markdown(
            extensions=["pymdownx.superfences"],
            extension_configs={
                "pymdownx.superfences": {
                    "custom_fences": [
                        {"name": "awkfl", "class": "mermaid", "format": am.fence_awkfl}
                    ]
                }
            },
        )
        return md.convert(f"```awkfl\n{source}\n```")

    def test_valid_block_becomes_a_mermaid_diagram(self):
        html = self.render(json.dumps(MINIMAL))
        self.assertIn('<pre class="mermaid"><code>flowchart LR', html)

    def test_invalid_block_fails_the_build(self):
        # superfences turns ordinary exceptions into plain text: the error
        # must stay a SuperFencesException so the build fails.
        with self.assertRaises(SuperFencesException):
            self.render(json.dumps({"nodes": []}))


class CommandLineTest(unittest.TestCase):
    def test_check_reports_invalid_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            valid = Path(tmp, "valid.awkfl")
            valid.write_text(json.dumps(MINIMAL), encoding="utf-8")
            invalid = Path(tmp, "invalid.awkfl")
            invalid.write_text(json.dumps({"nodes": []}), encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                self.assertEqual(am.main(["--check", str(valid)]), 0)
                self.assertEqual(am.main(["--check", str(valid), str(invalid)]), 1)
            self.assertIn("valid.awkfl: OK", out.getvalue())
            self.assertIn("invalid.awkfl", err.getvalue())


if __name__ == "__main__":
    unittest.main()
