"""Tests for dependency-aware Component Mode v4 runtime assembly."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from anki_template_generator.runtime.bundle_v4 import build_component_v4_javascript


class ComponentV4RuntimeBundleTests(unittest.TestCase):
    def test_scalar_content_and_native_cloze_need_no_runtime_without_custom_actions(self):
        config = {
            "field_content": {"Term": {"shape": "scalar"}},
            "front": [
                {"kind": "content", "source": {"field": "Term"}, "role": "focus"},
                {"kind": "anki_cloze", "source": {"field": "Term"}},
            ],
            "back": [],
        }
        self.assertIsNone(build_component_v4_javascript(config))

    def test_list_content_loads_only_shared_content_dependencies(self):
        config = {
            "field_content": {"Examples": {"shape": "list"}},
            "front": [
                {"kind": "content", "source": {"field": "Examples"}, "role": "context"}
            ],
            "back": [],
        }
        javascript = build_component_v4_javascript(config)
        self.assertIn("table_tokenizer.js", javascript)
        self.assertIn("content_v4.js", javascript)
        self.assertNotIn("attempt_persistence.js", javascript)
        self.assertNotIn("relation_v4.js", javascript)
        self.assertNotIn("answer_v4.js", javascript)

    def test_bounded_card_config_is_applied_before_content_and_task_parsers(self):
        config = {
            "field_content": {"Examples": {"shape": "list"}},
            "local_config": {"field": "CardConfig"},
            "front": [
                {"kind": "content", "source": {"field": "Examples"}, "role": "context"}
            ],
            "back": [],
        }
        javascript = build_component_v4_javascript(config)
        module = javascript.index("ATG V4 RUNTIME: card_config_v4.js")
        apply = javascript.index("AnkiTemplateV4CardConfig.apply(document)")
        tokenizer = javascript.index("ATG V4 RUNTIME: table_tokenizer.js")
        content = javascript.index("ATG V4 RUNTIME: content_v4.js")
        self.assertLess(module, apply)
        self.assertLess(apply, tokenizer)
        self.assertLess(tokenizer, content)
        self.assertEqual(javascript.count("AnkiTemplateV4CardConfig.apply(document)"), 1)

    def test_scalar_only_card_config_does_not_add_a_parser_runtime(self):
        config = {
            "field_content": {"Term": {"shape": "scalar"}},
            "local_config": {"field": "CardConfig"},
            "front": [
                {"kind": "content", "source": {"field": "Term"}, "role": "focus"}
            ],
            "back": [],
        }
        self.assertIsNone(build_component_v4_javascript(config))

    def test_task_dependencies_are_shared_and_task_modules_appear_once(self):
        config_path = ROOT / "examples" / "v4" / "03-relation-many-to-many" / "template.json"
        import json
        config = json.loads(config_path.read_text(encoding="utf-8"))
        javascript = build_component_v4_javascript(config)
        self.assertLess(javascript.index("ATG V4 RUNTIME: table_tokenizer.js"),
                        javascript.index("ATG V4 RUNTIME: content_v4.js"))
        self.assertLess(javascript.index("ATG V4 RUNTIME: attempt_persistence.js"),
                        javascript.index("ATG V4 RUNTIME: relation_v4.js"))
        for marker in ("table_tokenizer.js", "content_v4.js", "attempt_persistence.js", "relation_v4.js"):
            self.assertEqual(javascript.count("ATG V4 RUNTIME: " + marker), 1)

    def test_user_javascript_and_interaction_bindings_are_appended_after_runtime(self):
        config = {
            "front": [],
            "back": [],
            "interaction": {
                "keyboard": [{"key": "ArrowRight", "action": "reveal.hints.next"}],
                "user_actions": {"2": "reveal.hints.next"},
            },
        }
        javascript = build_component_v4_javascript(config, "window.example = true;")
        self.assertLess(javascript.index("interactions.js"), javascript.index("window.example"))
        self.assertLess(
            javascript.index("window.example"),
            javascript.rindex("window.AnkiTemplate.configureInteractions("),
        )
        self.assertIn('"2":"reveal.hints.next"', javascript)


if __name__ == "__main__":
    unittest.main()
