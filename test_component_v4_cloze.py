"""Contract tests for the Component Mode v4 native and randomized Cloze adapters."""
import html
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from anki_template_generator.component_mode.cloze_v4 import (
    ClozeRenderError, render_anki_cloze_node, render_randomized_cloze_node,
)
from anki_template_generator.runtime.cloze_v4 import load_component_v4_randomized_cloze_runtime


class ClozeRendererTests(unittest.TestCase):
    def setUp(self):
        self.shapes = {"ClozeVariants": {"shape": "list", "separator": "|"}}
        self.front = {
            "kind": "content", "id": "randomized-cloze",
            "source": {"field": "ClozeVariants"}, "role": "prompt",
            "render": "anki_cloze",
            "presentation": {"select": "random_one", "restore_on": "back"},
        }
        self.back = dict(self.front, presentation={"select": "restore"})

    def test_native_cloze_emits_exact_anki_filter(self):
        self.assertEqual(
            render_anki_cloze_node(
                {"kind": "anki_cloze", "source": {"field": "Text"}},
                {"Text": {"shape": "scalar"}},
            ),
            "{{cloze:Text}}",
        )

    def test_native_cloze_rejects_non_scalar_and_undeclared_sources(self):
        node = {"kind": "anki_cloze", "source": {"field": "Text"}}
        with self.assertRaises(ClozeRenderError):
            render_anki_cloze_node(node, {"Text": {"shape": "list"}})
        with self.assertRaises(ClozeRenderError):
            render_anki_cloze_node(node, {})

    def test_randomized_cloze_emits_raw_filtered_and_card_identity_carriers(self):
        markup = render_randomized_cloze_node(self.front, self.shapes, "front")
        match = re.search(r'data-atg-v4-random-cloze-config="([^"]*)"', markup)
        self.assertIsNotNone(match)
        self.assertEqual(json.loads(html.unescape(match.group(1)))["mode"], "random_one")
        self.assertIn("<template data-atg-v4-random-cloze-raw>{{ClozeVariants}}</template>", markup)
        self.assertIn("<template data-atg-v4-random-cloze-rendered>{{cloze:ClozeVariants}}</template>", markup)
        self.assertIn("{{CardID}}", markup)

    def test_back_uses_restore_mode(self):
        markup = render_randomized_cloze_node(self.back, self.shapes, "back")
        match = re.search(r'data-atg-v4-random-cloze-config="([^"]*)"', markup)
        self.assertEqual(json.loads(html.unescape(match.group(1)))["mode"], "restore")

    def test_randomized_cloze_rejects_shape_pairing_and_options_errors(self):
        with self.assertRaises(ClozeRenderError):
            render_randomized_cloze_node(self.front, {"ClozeVariants": {"shape": "scalar"}}, "front")
        with self.assertRaises(ClozeRenderError):
            render_randomized_cloze_node(self.front, self.shapes, "back")
        with self.assertRaises(ClozeRenderError):
            render_randomized_cloze_node(self.back, self.shapes, "front")
        with self.assertRaises(ClozeRenderError):
            render_randomized_cloze_node(dict(self.front, id="Bad ID"), self.shapes, "front")

    def test_runtime_loader_loads_dependencies_before_selector(self):
        runtime = load_component_v4_randomized_cloze_runtime()
        tokenizer = runtime.index("AnkiTemplateTableTokenizer")
        persistence = runtime.index("Shared attempt identity and guarded JSON persistence")
        content = runtime.index("Generic Component Mode v4 Content")
        randomized = runtime.index("Component Mode v4 Randomized Cloze selector")
        self.assertLess(tokenizer, content)
        self.assertLess(persistence, randomized)
        self.assertLess(content, randomized)


if __name__ == "__main__":
    unittest.main()
