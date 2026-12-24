"""Contract tests for the Component Mode v4 generic Content renderer."""

import html
import json
import re
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from anki_template_generator.component_mode.content_v4 import (
    ContentRenderError,
    content_node_requires_runtime,
    render_content_node,
)
from anki_template_generator.runtime.content_v4 import load_component_v4_content_runtime


class V4ActiveSectionThemeTests(unittest.TestCase):
    def test_selected_content_section_marker_is_defined_in_both_v4_themes(self):
        selector = '.atg-v4-content[data-atg-active-section="true"]'
        for theme in ("editorial", "aubade"):
            stylesheet = (
                ROOT / "src" / "anki_template_generator" / "assets"
                / "themes" / theme / "content-v4.css"
            )
            css = stylesheet.read_text(encoding="utf-8")
            with self.subTest(theme=theme):
                self.assertIn(selector, css)
                self.assertIn("var(--atg-color-active-marker-strong)", css)


class ContentRendererTests(unittest.TestCase):
    def setUp(self):
        self.shapes = {
            "Term": {"shape": "scalar"},
            "Examples": {"shape": "list", "separator": "||"},
            "Facts": {
                "shape": "table",
                "row_separator": "\n#",
                "column_separator": "::",
                "columns": [
                    {"name": "term"},
                    {"name": "enabled", "type": "boolean"},
                    {"name": "score", "type": "number"},
                ],
            },
        }

    @staticmethod
    def node(field, role="context", **options):
        return {
            "kind": "content",
            "source": {"field": field},
            "role": role,
            **options,
        }

    @staticmethod
    def config_from_markup(markup):
        match = re.search(r'data-atg-v4-config="([^"]*)"', markup)
        if not match:
            raise AssertionError("v4 renderer did not emit its config attribute")
        return json.loads(html.unescape(match.group(1)))

    def test_scalar_content_uses_direct_anki_html_substitution(self):
        markup = render_content_node(
            self.node("Term", role="focus", label="Word"),
            self.shapes,
        )
        self.assertIn("{{#Term}}", markup)
        self.assertIn("{{Term}}", markup)
        self.assertIn("{{/Term}}", markup)
        self.assertIn('class="atg-v4-content atg-v4-content--focus"', markup)
        self.assertIn("Word", markup)
        self.assertNotIn("data-atg-v4-source", markup)
        self.assertEqual(self.config_from_markup(markup)["shape"], "scalar")

    def test_label_is_escaped_as_visible_text_and_field_as_attribute(self):
        markup = render_content_node(
            self.node("Term", label='<img src="x">& quote'),
            self.shapes,
        )
        self.assertIn('&lt;img src="x"&gt;&amp; quote', markup)
        self.assertNotIn('<img src="x">', markup)
        self.assertIn('data-atg-v4-field="Term"', markup)

    def test_literal_anki_template_tokens_in_labels_and_separators_are_protected(self):
        markup = render_content_node(
            self.node("Examples", label="{{not_a_field}}"),
            {"Examples": {"shape": "list", "separator": "{{delimiter}}"}},
        )
        self.assertIn("&#123;&#123;not_a_field&#125;&#125;", markup)
        config = self.config_from_markup(markup)
        self.assertEqual(config["separator"], "{{delimiter}}")

    def test_list_content_emits_inert_source_and_presentation_config(self):
        markup = render_content_node(
            self.node(
                "Examples",
                label="Examples",
                presentation={
                    "mode": "expand",
                    "initial_visible": 2,
                    "display_limit": 5,
                    "order": "random",
                },
            ),
            self.shapes,
        )
        config = self.config_from_markup(markup)
        self.assertEqual(config["shape"], "list")
        self.assertEqual(config["separator"], "||")
        self.assertEqual(
            config["presentation"],
            {
                "mode": "expand",
                "initial_visible": 2,
                "display_limit": 5,
                "order": "random",
            },
        )
        self.assertIn("<template", markup)
        self.assertIn("data-atg-v4-source", markup)
        self.assertIn("{{Examples}}", markup)

    def test_list_limit_requires_positive_count_and_has_no_expand_options(self):
        markup = render_content_node(
            self.node("Examples", presentation={"mode": "limit", "limit": 3}),
            self.shapes,
        )
        self.assertEqual(
            self.config_from_markup(markup)["presentation"],
            {"mode": "limit", "limit": 3, "order": "original"},
        )
        with self.assertRaisesRegex(ContentRenderError, "positive integer limit"):
            render_content_node(
                self.node("Examples", presentation={"mode": "limit", "limit": 0}),
                self.shapes,
            )

    def test_expand_display_limit_cannot_be_smaller_than_initial_visible(self):
        with self.assertRaisesRegex(ContentRenderError, "at least initial_visible"):
            render_content_node(
                self.node(
                    "Examples",
                    presentation={
                        "mode": "expand",
                        "initial_visible": 3,
                        "display_limit": 2,
                    },
                ),
                self.shapes,
            )

    def test_table_content_keeps_typed_columns_and_table_presentation(self):
        markup = render_content_node(
            self.node(
                "Facts",
                role="recall",
                presentation={
                    "show_columns": ["term", "score"],
                    "order": {"by": "score", "direction": "desc"},
                },
            ),
            self.shapes,
        )
        config = self.config_from_markup(markup)
        self.assertEqual(config["shape"], "table")
        self.assertEqual(config["row_separator"], "\n#")
        self.assertEqual(config["column_separator"], "::")
        self.assertEqual(
            config["columns"],
            [
                {"name": "term", "type": "text"},
                {"name": "enabled", "type": "boolean"},
                {"name": "score", "type": "number"},
            ],
        )
        self.assertEqual(
            config["presentation"],
            {
                "order": {"by": "score", "direction": "desc"},
                "show_columns": ["term", "score"],
            },
        )

    def test_scalar_and_table_reject_list_visibility_options(self):
        with self.assertRaisesRegex(ContentRenderError, "Scalar Content"):
            render_content_node(
                self.node("Term", presentation={"mode": "all"}),
                self.shapes,
            )
        with self.assertRaisesRegex(ContentRenderError, "Table presentation"):
            render_content_node(
                self.node("Facts", presentation={"mode": "step"}),
                self.shapes,
            )

    def test_column_sort_is_only_valid_for_table(self):
        with self.assertRaisesRegex(ContentRenderError, "requires a Table"):
            render_content_node(
                self.node(
                    "Examples",
                    presentation={"order": {"by": "score"}},
                ),
                self.shapes,
            )

    def test_randomized_cloze_is_rejected_by_generic_renderer(self):
        with self.assertRaisesRegex(ContentRenderError, "Randomized Cloze"):
            render_content_node(
                self.node(
                    "Examples",
                    render="anki_cloze",
                    id="cloze-choice",
                    presentation={"select": "random_one", "restore_on": "back"},
                ),
                self.shapes,
            )

    def test_field_and_shape_references_must_be_declared(self):
        with self.assertRaisesRegex(ContentRenderError, "valid Anki field"):
            render_content_node(self.node("Bad<field>"), self.shapes)
        with self.assertRaisesRegex(ContentRenderError, "no declared"):
            render_content_node(self.node("Missing"), self.shapes)

    def test_v4_runtime_loader_bundles_table_tokenizer_before_content_runtime(self):
        source = load_component_v4_content_runtime()
        tokenizer = source.index("Shared delimiter-aware table tokenization")
        runtime = source.index("Generic Component Mode v4 Content and Presentation runtime")
        self.assertLess(tokenizer, runtime)
        self.assertIn("AnkiTemplateTableTokenizer", source)
        self.assertIn("AnkiTemplateV4Content", source)

    def test_runtime_requirement_tracks_only_list_and_table_shapes(self):
        self.assertFalse(
            content_node_requires_runtime(self.node("Term"), self.shapes)
        )
        self.assertTrue(
            content_node_requires_runtime(self.node("Examples"), self.shapes)
        )
        self.assertTrue(
            content_node_requires_runtime(self.node("Facts"), self.shapes)
        )

    def test_invalid_table_column_descriptor_is_reported_as_renderer_error(self):
        malformed = {
            "Broken": {
                "shape": "table",
                "columns": [{"name": "has space"}],
            }
        }
        with self.assertRaisesRegex(ContentRenderError, "unique identifier"):
            render_content_node(self.node("Broken"), malformed)


if __name__ == "__main__":
    unittest.main()
