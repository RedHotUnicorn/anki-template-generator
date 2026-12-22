"""Contract tests for the Component Mode v4 Relation renderer."""

import html
import json
import re
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from anki_template_generator.component_mode.relation_v4 import (
    RelationRenderError,
    render_relation_task,
    render_task_result_node,
)
from anki_template_generator.runtime.relation_v4 import (
    load_component_v4_relation_runtime,
)


class RelationRendererTests(unittest.TestCase):
    def setUp(self):
        self.shapes = {
            "Cities": {
                "shape": "table",
                "columns": [
                    {"name": "id"},
                    {"name": "short"},
                    {"name": "rich"},
                ],
            },
            "Categories": {
                "shape": "table",
                "columns": [
                    {"name": "id"},
                    {"name": "short"},
                    {"name": "rich"},
                ],
            },
            "Relations": {
                "shape": "table",
                "columns": [
                    {"name": "source_id"},
                    {"name": "target_id"},
                ],
            },
            "CategoryDistractors": {
                "shape": "table",
                "columns": [{"name": "id"}],
            },
        }
        self.task = {
            "kind": "task",
            "task": "relation",
            "id": "city-categories",
            "source_pool": {"field": "Cities"},
            "target_pool": {"field": "Categories"},
            "expected_relations": {"field": "Relations"},
            "distractors": {
                "target": {"field": "CategoryDistractors"},
            },
        }

    def config_from_markup(self, markup):
        match = re.search(r'data-atg-v4-relation-config="([^"]*)"', markup)
        if not match:
            self.fail("Relation renderer did not emit its config attribute")
        return json.loads(html.unescape(match.group(1)))

    def test_front_renderer_emits_task_config_and_all_field_carriers(self):
        markup = render_relation_task(self.task, self.shapes)
        config = self.config_from_markup(markup)
        self.assertEqual(config["id"], "city-categories")
        self.assertEqual(config["direction"], "source_to_target")
        self.assertEqual(config["source_pool"]["field"], "Cities")
        self.assertEqual(config["target_pool"]["field"], "Categories")
        self.assertEqual(config["expected_relations"]["field"], "Relations")
        self.assertIn('data-atg-v4-relation-field="source_pool"', markup)
        self.assertIn('{{Cities}}', markup)
        self.assertIn('{{Categories}}', markup)
        self.assertIn('{{Relations}}', markup)
        self.assertIn('{{CategoryDistractors}}', markup)
        self.assertIn('data-atg-v4-relation-mount', markup)

    def test_front_renderer_keeps_expected_pairs_out_of_visible_markup(self):
        markup = render_relation_task(self.task, self.shapes)
        expected_carrier = '<template data-atg-v4-relation-field="expected_relations">{{Relations}}</template>'
        self.assertIn(expected_carrier, markup)
        self.assertEqual(markup.count("{{Relations}}"), 1)

    def test_back_result_resolves_front_task_and_carries_same_context(self):
        markup = render_task_result_node(
            {"kind": "task_result", "for": "city-categories"},
            [self.task],
            self.shapes,
        )
        config = self.config_from_markup(markup)
        self.assertEqual(config["id"], "city-categories")
        self.assertIn('data-atg-v4-relation-result', markup)
        self.assertIn('data-atg-v4-relation-result-mount', markup)
        self.assertIn('{{Relations}}', markup)

    def test_back_result_accepts_task_mapping(self):
        markup = render_task_result_node(
            {"kind": "task_result", "for": "city-categories"},
            {"city-categories": self.task},
            self.shapes,
        )
        self.assertIn('data-atg-v4-relation-result', markup)

    def test_back_result_rejects_unknown_or_non_relation_front_task(self):
        with self.assertRaises(RelationRenderError):
            render_task_result_node(
                {"kind": "task_result", "for": "missing"},
                [self.task],
                self.shapes,
            )

        other = dict(self.task, task="reorder")
        with self.assertRaises(RelationRenderError):
            render_task_result_node(
                {"kind": "task_result", "for": "city-categories"},
                [other],
                self.shapes,
            )

    def test_relation_renderer_rejects_invalid_table_contracts(self):
        invalid_shapes = dict(self.shapes)
        invalid_shapes["Cities"] = {
            "shape": "table",
            "columns": [{"name": "id"}],
        }
        with self.assertRaises(RelationRenderError):
            render_relation_task(self.task, invalid_shapes)

        invalid_shapes = dict(self.shapes)
        invalid_shapes["Relations"] = {
            "shape": "table",
            "columns": [{"name": "source_id"}, {"name": "wrong"}],
        }
        with self.assertRaises(RelationRenderError):
            render_relation_task(self.task, invalid_shapes)

    def test_relation_renderer_rejects_bad_separators_and_column_types(self):
        invalid_shapes = dict(self.shapes)
        invalid_shapes["Cities"] = dict(
            self.shapes["Cities"],
            row_separator="::",
            column_separator=":",
        )
        with self.assertRaises(RelationRenderError):
            render_relation_task(self.task, invalid_shapes)

        invalid_shapes = dict(self.shapes)
        invalid_shapes["Cities"] = {
            "shape": "table",
            "columns": [
                {"name": "id", "type": []},
                {"name": "short"},
            ],
        }
        with self.assertRaises(RelationRenderError):
            render_relation_task(self.task, invalid_shapes)


    def test_expected_relation_column_order_is_data_driven(self):
        shapes = dict(self.shapes)
        shapes["Relations"] = {
            "shape": "table",
            "columns": [
                {"name": "target_id"},
                {"name": "source_id"},
            ],
        }
        markup = render_relation_task(self.task, shapes)
        config = self.config_from_markup(markup)
        self.assertEqual(
            [column["name"] for column in config["expected_relations"]["columns"]],
            ["target_id", "source_id"],
        )

    def test_direction_and_task_id_are_validated(self):
        invalid_task = dict(self.task, direction="sideways")
        with self.assertRaises(RelationRenderError):
            render_relation_task(invalid_task, self.shapes)

        invalid_task = dict(self.task, id="Not A Valid ID")
        with self.assertRaises(RelationRenderError):
            render_relation_task(invalid_task, self.shapes)

    def test_no_javascript_fallback_exposes_pool_values_not_an_empty_card(self):
        front = render_relation_task(self.task, self.shapes)
        back = render_task_result_node(
            {"kind": "task_result", "for": "city-categories"},
            [self.task],
            self.shapes,
        )
        self.assertIn("<noscript>", front)
        self.assertIn("{{Cities}}", front)
        self.assertIn("{{Categories}}", front)
        self.assertNotIn("{{Relations}}", front.split("<noscript>", 1)[1])
        self.assertIn("{{Relations}}", back.split("<noscript>", 1)[1])

    def test_runtime_loader_includes_parser_dependencies_in_order(self):
        runtime = load_component_v4_relation_runtime()
        tokenizer = runtime.index("AnkiTemplateTableTokenizer")
        persistence = runtime.index("AnkiTemplateAttemptPersistence")
        content = runtime.index("AnkiTemplateV4Content")
        relation = runtime.index("AnkiTemplateV4Relation")
        self.assertLess(tokenizer, persistence)
        self.assertLess(persistence, content)
        self.assertLess(content, relation)
        self.assertNotIn("AnkiTemplateActivity", runtime)


if __name__ == "__main__":
    unittest.main()
