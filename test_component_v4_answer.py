"""Contract tests for the Component Mode v4 Answer renderer."""
import html
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from anki_template_generator.component_mode.answer_v4 import (
    AnswerRenderError,
    render_answer_task,
    render_task_result_node,
)
from anki_template_generator.runtime.answer_v4 import load_component_v4_answer_runtime
from anki_template_generator.config.component_v4 import validate_component_v4_semantics


class AnswerRendererTests(unittest.TestCase):
    def setUp(self):
        self.shapes = {
            "Questions": {"shape": "list", "separator": "|"},
            "AnswerRegex": {"shape": "scalar"},
        }
        self.task = {
            "kind": "task", "task": "answer", "id": "main-qa",
            "prompt": {"source": {"field": "Questions"}, "choose": "random_one"},
            "response": {"kind": "text"},
            "evaluation": {"kind": "regex", "pattern_source": {"field": "AnswerRegex"}},
        }

    def config_from_markup(self, markup):
        match = re.search(r'data-atg-v4-answer-config="([^"]*)"', markup)
        self.assertIsNotNone(match)
        return json.loads(html.unescape(match.group(1)))

    def test_front_emits_config_and_both_field_carriers(self):
        markup = render_answer_task(self.task, self.shapes)
        config = self.config_from_markup(markup)
        self.assertEqual(config["id"], "main-qa")
        self.assertEqual(config["prompt"]["field"], "Questions")
        self.assertEqual(config["pattern"]["field"], "AnswerRegex")
        self.assertEqual(config["response"], {"kind": "text", "show_label": False})
        self.assertIn("data-atg-v4-answer-mount", markup)
        self.assertIn("{{Questions}}", markup)
        self.assertIn("{{AnswerRegex}}", markup)
        self.assertIn("{{CardID}}", markup)

    def test_back_result_resolves_front_answer_task(self):
        markup = render_task_result_node(
            {"kind": "task_result", "for": "main-qa"}, [self.task], self.shapes
        )
        self.assertIn("data-atg-v4-answer-result", markup)
        self.assertIn("data-atg-v4-answer-result-mount", markup)
        self.assertIn("{{Questions}}", markup)
        self.assertIn("{{AnswerRegex}}", markup)

    def test_back_result_accepts_task_mapping(self):
        markup = render_task_result_node(
            {"kind": "task_result", "for": "main-qa"}, {"main-qa": self.task}, self.shapes
        )
        self.assertIn("data-atg-v4-answer-result", markup)

    def test_back_result_rejects_unknown_or_non_answer_task(self):
        with self.assertRaises(AnswerRenderError):
            render_task_result_node({"kind": "task_result", "for": "missing"}, [self.task], self.shapes)
        with self.assertRaises(AnswerRenderError):
            render_task_result_node(
                {"kind": "task_result", "for": "main-qa"},
                [dict(self.task, task="reorder")], self.shapes
            )

    def test_prompt_is_optional_but_regex_scalar_is_required(self):
        task = dict(self.task)
        task.pop("prompt")
        config = self.config_from_markup(render_answer_task(task, self.shapes))
        self.assertIsNone(config["prompt"])
        invalid = dict(self.shapes, AnswerRegex={"shape": "list"})
        with self.assertRaises(AnswerRenderError):
            render_answer_task(self.task, invalid)

    def test_response_placeholder_and_label_are_independent_opt_ins(self):
        task = dict(
            self.task,
            response={
                "kind": "text",
                "placeholder": "Enter answer",
                "label": "Your response",
                "show_label": True,
            },
        )
        markup = render_answer_task(task, self.shapes)
        config = self.config_from_markup(markup)
        self.assertEqual(
            config["response"],
            {
                "kind": "text",
                "show_label": True,
                "placeholder": "Enter answer",
                "label": "Your response",
            },
        )

        hidden_task = dict(
            self.task,
            response={"kind": "text", "placeholder": "Enter answer"},
        )
        hidden_config = self.config_from_markup(render_answer_task(hidden_task, self.shapes))
        self.assertFalse(hidden_config["response"]["show_label"])
        self.assertEqual(hidden_config["response"]["placeholder"], "Enter answer")

    def test_response_rejects_invalid_label_placeholder_and_visibility(self):
        for response in (
            {"kind": "text", "placeholder": " "},
            {"kind": "text", "label": ""},
            {"kind": "text", "show_label": "yes"},
        ):
            with self.subTest(response=response):
                task = dict(self.task, response=response)
                with self.assertRaises(AnswerRenderError):
                    render_answer_task(task, self.shapes)

    def test_v4_semantic_validator_accepts_optional_response_presentation(self):
        config_path = ROOT / "examples" / "v4" / "05-answer-regex" / "template.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        config["front"][0]["response"] = {
            "kind": "text",
            "placeholder": "Enter answer",
            "label": "Answer",
            "show_label": True,
        }
        validate_component_v4_semantics(config)

    def test_v4_semantic_validator_rejects_invalid_response_options(self):
        config_path = ROOT / "examples" / "v4" / "05-answer-regex" / "template.json"
        base = json.loads(config_path.read_text(encoding="utf-8"))
        for response, expected in (
            ({"kind": "text", "show_label": "yes"}, "show_label"),
            ({"kind": "text", "placeholder": " "}, "placeholder"),
            ({"kind": "text", "label": ""}, "label"),
        ):
            config = json.loads(json.dumps(base))
            config["front"][0]["response"] = response
            with self.subTest(response=response):
                with self.assertRaisesRegex(ValueError, expected):
                    validate_component_v4_semantics(config)

    def test_runtime_keeps_labels_opt_in_and_placeholder_in_field(self):
        runtime = load_component_v4_answer_runtime()
        self.assertIn("response.show_label === true", runtime)
        self.assertIn('input.setAttribute("placeholder", response.placeholder)', runtime)
        self.assertIn('showLabel ? responseLabel : (response.placeholder || "Answer")', runtime)

    def test_no_javascript_fallback_keeps_original_field_values(self):
        markup = render_answer_task(self.task, self.shapes)
        self.assertIn("<noscript>", markup)
        self.assertIn("{{Questions}}", markup.split("<noscript>", 1)[1])
        self.assertIn("{{AnswerRegex}}", markup.split("<noscript>", 1)[1])

    def test_runtime_loader_orders_dependencies_before_answer(self):
        runtime = load_component_v4_answer_runtime()
        persistence = runtime.index("AnkiTemplateAttemptPersistence")
        content = runtime.index("AnkiTemplateV4Content")
        answer = runtime.index("AnkiTemplateV4Answer")
        self.assertLess(persistence, content)
        self.assertLess(content, answer)
        self.assertNotIn("AnkiTemplateV4Relation", runtime)
        self.assertNotIn("AnkiTemplateV4Reorder", runtime)


if __name__ == "__main__":
    unittest.main()
