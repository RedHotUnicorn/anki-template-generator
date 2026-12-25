"""Contract tests for the Component Mode v4 Reveal renderer."""
import html
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from anki_template_generator.component_mode.reveal_v4 import (
    RevealRenderError,
    render_reveal_task,
)
from anki_template_generator.runtime.reveal_v4 import load_component_v4_reveal_runtime
from anki_template_generator.runtime.resources import load_reveal_v4_css


class RevealRendererTests(unittest.TestCase):
    def setUp(self):
        self.shapes = {"Hints": {"shape": "list", "separator": "|"}}
        self.task = {
            "kind": "task",
            "task": "reveal",
            "id": "progressive-hint",
            "source": {"field": "Hints"},
        }

    def config_from_markup(self, markup):
        match = re.search(r'data-atg-v4-reveal-config="([^"]*)"', markup)
        self.assertIsNotNone(match)
        return json.loads(html.unescape(match.group(1)))

    def test_front_renderer_emits_default_contract_and_list_carrier(self):
        markup = render_reveal_task(self.task, self.shapes)
        config = self.config_from_markup(markup)
        self.assertEqual(config, {
            "id": "progressive-hint",
            "source": {"field": "Hints", "separator": "|"},
            "placeholder": "?",
            "behavior": "stop",
            "order": "original",
            "action_scope": "reveal.progressive-hint",
        })
        self.assertIn('data-atg-v4-reveal', markup)
        self.assertIn('data-anki-action-scope="reveal.progressive-hint"', markup)
        self.assertIn('<template data-atg-v4-reveal-source>{{Hints}}</template>', markup)
        self.assertIn('data-atg-v4-reveal-previous hidden disabled', markup)
        self.assertIn('data-atg-v4-reveal-next hidden', markup)
        self.assertNotIn('class="atg-v4-reveal__label"', markup)
        self.assertIn('class="atg-v4-reveal__controls"', markup)
        self.assertIn('data-atg-v4-reveal-value', markup)
        self.assertIn('0 / 0', markup)
        self.assertIn('aria-label="Previous hint"', markup)
        self.assertIn('aria-label="Reveal next hint"', markup)

    def test_custom_placeholder_behavior_order_and_separator_are_carried(self):
        shapes = {"Hints": {"shape": "list", "separator": "##"}}
        task = dict(
            self.task,
            placeholder="Think first",
            behavior="cycle",
            order="random",
        )
        config = self.config_from_markup(render_reveal_task(task, shapes))
        self.assertEqual(config["source"]["separator"], "##")
        self.assertEqual(config["placeholder"], "Think first")
        self.assertEqual(config["behavior"], "cycle")
        self.assertEqual(config["order"], "random")

    def test_placeholder_is_html_escaped_and_config_cannot_create_anki_template_tokens(self):
        task = dict(self.task, placeholder='<img src=x onerror="x"> {{field}}')
        markup = render_reveal_task(task, self.shapes)
        self.assertIn("&lt;img", markup)
        self.assertIn("&#123;&#123;field&#125;&#125;", markup)
        self.assertEqual(
            self.config_from_markup(markup)["placeholder"],
            '<img src=x onerror="x"> {{field}}',
        )

    def test_no_javascript_fallback_preserves_the_original_field(self):
        markup = render_reveal_task(self.task, self.shapes)
        fallback = markup.split("<noscript>", 1)[1]
        self.assertIn("{{Hints}}", fallback)
        self.assertIn("Original List values", fallback)

    def test_renderer_rejects_wrong_task_shape_and_invalid_options(self):
        with self.assertRaises(RevealRenderError):
            render_reveal_task(dict(self.task, task="answer"), self.shapes)
        with self.assertRaises(RevealRenderError):
            render_reveal_task(dict(self.task, id="Bad ID"), self.shapes)
        with self.assertRaises(RevealRenderError):
            render_reveal_task(dict(self.task, behavior="wrap"), self.shapes)
        with self.assertRaises(RevealRenderError):
            render_reveal_task(dict(self.task, order="sorted"), self.shapes)
        with self.assertRaises(RevealRenderError):
            render_reveal_task(dict(self.task, placeholder=[]), self.shapes)

    def test_renderer_requires_a_declared_list_and_valid_separator(self):
        with self.assertRaises(RevealRenderError):
            render_reveal_task(self.task, {"Hints": {"shape": "scalar"}})
        with self.assertRaises(RevealRenderError):
            render_reveal_task(self.task, {"Hints": {"shape": "list", "separator": ""}})
        with self.assertRaises(RevealRenderError):
            render_reveal_task(self.task, {})

    def test_runtime_loader_loads_list_dependencies_without_attempt_persistence(self):
        runtime = load_component_v4_reveal_runtime()
        tokenizer = runtime.index("AnkiTemplateTableTokenizer")
        content = runtime.index("AnkiTemplateV4Content")
        reveal = runtime.index("AnkiTemplateV4Reveal")
        self.assertLess(tokenizer, content)
        self.assertLess(content, reveal)
        self.assertNotIn("AnkiTemplateAttemptPersistence", runtime)

    def test_reveal_runtime_wires_both_visible_navigation_controls(self):
        runtime = load_component_v4_reveal_runtime()
        self.assertIn('data-atg-v4-reveal-previous', runtime)
        self.assertIn('previous.addEventListener("click", controller.previous)', runtime)
        self.assertIn('button.addEventListener("click", controller.next)', runtime)
        self.assertIn('previous.disabled = state.index <= 0', runtime)

    def test_editorial_css_is_card_scoped_and_uses_shared_tokens(self):
        css = load_reveal_v4_css("atg-test-card")
        self.assertIn(".anki-component-card.atg-test-card .atg-v4-reveal", css)
        self.assertIn("var(--atg-color-border)", css)
        self.assertIn(".atg-v4-reveal__previous", css)
        self.assertIn(".atg-v4-reveal__button", css)
        self.assertIn("width: 44px;", css)
        self.assertNotIn("__ATG_CARD_SCOPE__", css)


if __name__ == "__main__":
    unittest.main()
