"""Contract tests for the Component Mode v4 Reorder renderer."""
import html
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from anki_template_generator.component_mode.reorder_v4 import (
    ReorderRenderError,
    render_reorder_task,
    render_task_result_node,
)
from anki_template_generator.runtime.reorder_v4 import (
    load_component_v4_reorder_runtime,
)


class ReorderRendererTests(unittest.TestCase):
    def setUp(self):
        self.shapes = {
            "Clauses": {
                "shape": "table",
                "columns": [
                    {"name": "position", "type": "number"},
                    {"name": "value", "type": "text"},
                ],
            }
        }
        self.task = {
            "kind": "task",
            "task": "reorder",
            "id": "sql-order",
            "items": {"field": "Clauses"},
        }

    def config_from_markup(self, markup):
        match = re.search(r'data-atg-v4-reorder-config="([^"]*)"', markup)
        if not match:
            self.fail("Reorder renderer did not emit its config attribute")
        return json.loads(html.unescape(match.group(1)))

    def test_front_renderer_emits_task_config_and_table_carrier(self):
        markup = render_reorder_task(self.task, self.shapes)
        config = self.config_from_markup(markup)
        self.assertEqual(config["id"], "sql-order")
        self.assertEqual(config["items"]["field"], "Clauses")
        self.assertEqual(
            [column["name"] for column in config["items"]["columns"]],
            ["position", "value"],
        )
        self.assertIn("data-atg-v4-reorder-mount", markup)
        self.assertIn(
            '<template data-atg-v4-reorder-field="items">{{Clauses}}</template>',
            markup,
        )

    def test_front_copy_avoids_redundant_title_and_count(self):
        runtime = load_component_v4_reorder_runtime()
        self.assertIn("Drag a handle or use move actions to reorder.", runtime)
        self.assertNotIn("Arrange the items", runtime)
        self.assertNotIn('state.orderIds.length + " items"', runtime)

    def test_back_result_resolves_front_reorder_task(self):
        markup = render_task_result_node(
            {"kind": "task_result", "for": "sql-order"},
            [self.task],
            self.shapes,
        )
        config = self.config_from_markup(markup)
        self.assertEqual(config["id"], "sql-order")
        self.assertIn("data-atg-v4-reorder-result", markup)
        self.assertIn("data-atg-v4-reorder-result-mount", markup)
        self.assertIn("{{Clauses}}", markup)

    def test_back_result_accepts_task_mapping(self):
        markup = render_task_result_node(
            {"kind": "task_result", "for": "sql-order"},
            {"sql-order": self.task},
            self.shapes,
        )
        self.assertIn("data-atg-v4-reorder-result", markup)

    def test_back_result_rejects_unknown_or_non_reorder_task(self):
        with self.assertRaises(ReorderRenderError):
            render_task_result_node(
                {"kind": "task_result", "for": "missing"},
                [self.task],
                self.shapes,
            )
        with self.assertRaises(ReorderRenderError):
            render_task_result_node(
                {"kind": "task_result", "for": "sql-order"},
                [dict(self.task, task="relation")],
                self.shapes,
            )

    def test_renderer_rejects_invalid_shapes_columns_and_separators(self):
        invalid = dict(self.shapes, Clauses={"shape": "list"})
        with self.assertRaises(ReorderRenderError):
            render_reorder_task(self.task, invalid)
        invalid = dict(self.shapes, Clauses={
            "shape": "table",
            "columns": [
                {"name": "position", "type": "text"},
                {"name": "value", "type": "text"},
            ],
        })
        with self.assertRaises(ReorderRenderError):
            render_reorder_task(self.task, invalid)
        invalid = dict(self.shapes, Clauses={
            "shape": "table",
            "row_separator": "::",
            "column_separator": ":",
            "columns": [
                {"name": "position", "type": "number"},
                {"name": "value", "type": "text"},
            ],
        })
        with self.assertRaises(ReorderRenderError):
            render_reorder_task(self.task, invalid)

    def test_no_javascript_fallback_exposes_original_table(self):
        front = render_reorder_task(self.task, self.shapes)
        back = render_task_result_node(
            {"kind": "task_result", "for": "sql-order"},
            [self.task],
            self.shapes,
        )
        self.assertIn("<noscript>", front)
        self.assertIn("{{Clauses}}", front.split("<noscript>", 1)[1])
        self.assertIn("{{Clauses}}", back.split("<noscript>", 1)[1])

    def test_mobile_drag_handle_uses_css_grip_not_a_font_glyph(self):
        runtime = (
            ROOT / "src" / "anki_template_generator" / "assets"
            / "runtime" / "reorder_v4.js"
        ).read_text(encoding="utf-8")
        self.assertNotIn("↕", runtime)
        self.assertIn('makeElement(doc, "button", "atg-v4-reorder__handle", "")', runtime)
        for theme in ("editorial", "aubade"):
            css = (
                ROOT / "src" / "anki_template_generator" / "assets"
                / "themes" / theme / "reorder-v4.css"
            ).read_text(encoding="utf-8")
            with self.subTest(theme=theme):
                self.assertIn(".atg-v4-reorder__handle::before", css)
                self.assertIn("radial-gradient(currentColor", css)

    def test_runtime_loader_includes_v4_dependencies_in_order(self):
        runtime = load_component_v4_reorder_runtime()
        tokenizer = runtime.index("AnkiTemplateTableTokenizer")
        persistence = runtime.index("AnkiTemplateAttemptPersistence")
        content = runtime.index("AnkiTemplateV4Content")
        reorder = runtime.index("AnkiTemplateV4Reorder")
        self.assertLess(tokenizer, persistence)
        self.assertLess(persistence, content)
        self.assertLess(content, reorder)
        self.assertNotIn("AnkiTemplateSequence", runtime)
        self.assertNotIn("AnkiTemplateActivity", runtime)


if __name__ == "__main__":
    unittest.main()
