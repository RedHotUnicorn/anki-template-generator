"""Tests for the paired Categorize Activity Component Mode components."""
import json
import tempfile
import unittest
from pathlib import Path

import generator

generate_component_template = generator.generate_component_template
validate_component_config = generator.validate_component_config


def valid_config():
    return {
        "schema_version": 3,
        "name": "Categorize Test",
        "front": [{
            "type": "categorize",
            "id": "places",
            "facts_field": "Facts",
            "source": {"label": "Places", "dimension_field": "PlaceNames"},
            "target": {
                "label": "Categories",
                "dimension_field": "CategoryNames",
                "distractors_field": "ExtraCategories",
            },
            "direction": "source_to_target",
            "selection": {"mode": "all"},
        }],
        "back": [{"type": "categorize_reveal", "for": "places"}],
        "interaction": {
            "user_actions": {
                "2": "activity.group_previous",
                "3": "activity.group_next",
                "4": "activity.question_previous",
                "5": "activity.question_next",
                "6": "diagnostics.toggle",
                "7": "activity.answer_toggle",
                "8": "activity.overview_toggle",
            }
        },
    }


class CategorizeComponentTests(unittest.TestCase):
    def test_component_pair_infers_all_referenced_fields_without_schema_upgrade(self):
        fields, front, back, _header, interaction = validate_component_config(valid_config())
        self.assertEqual(
            fields,
            ["Facts", "PlaceNames", "CategoryNames", "ExtraCategories"],
        )
        self.assertEqual(front[0]["type"], "categorize")
        self.assertEqual(back[0]["type"], "categorize_reveal")
        self.assertEqual(back[0]["activity_config"]["id"], "places")
        self.assertEqual(interaction["user_actions"]["7"], "activity.answer_toggle")
        self.assertEqual(valid_config()["schema_version"], 3)

    def test_activity_example_enables_per_note_selection_overrides(self):
        config_path = Path(__file__).parent / "examples" / "v3" / "06-categorize" / "template.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        fields, _front, _back, _header, _interaction = validate_component_config(config)
        self.assertIn("CardConfig", fields)
        with tempfile.TemporaryDirectory() as directory:
            output = generate_component_template(config, Path(directory))
            front = (output / "front.html").read_text(encoding="utf-8")
            back = (output / "back.html").read_text(encoding="utf-8")
            javascript = (output / "javascript.js").read_text(encoding="utf-8")
        self.assertIn("data-atg-local-config", front)
        self.assertIn("data-atg-local-config", back)
        self.assertIn("function applyLocalCardConfig", javascript)
        self.assertIn("AnkiTemplateActivityUi", javascript)

    def test_categorize_requires_paired_back_reveal(self):
        config = valid_config()
        config["back"] = []
        with self.assertRaisesRegex(ValueError, "exactly one categorize_reveal"):
            validate_component_config(config)

    def test_reveal_must_reference_the_front_activity(self):
        config = valid_config()
        config["back"][0]["for"] = "missing"
        with self.assertRaisesRegex(ValueError, "must reference a Categorize component"):
            validate_component_config(config)

    def test_direction_and_selection_options_are_validated(self):
        config = valid_config()
        config["front"][0]["direction"] = "sideways"
        with self.assertRaisesRegex(ValueError, "direction"):
            validate_component_config(config)

        config = valid_config()
        config["front"][0]["selection"] = {"mode": "random"}
        with self.assertRaisesRegex(ValueError, "selection.count"):
            validate_component_config(config)

    def test_activity_user_actions_are_rejected_without_categorize(self):
        config = valid_config()
        config["front"] = [{"type": "term", "field": "Term"}]
        config["back"] = [{"type": "term", "field": "Term"}]
        config["interaction"]["user_actions"]["7"] = "activity.answer_toggle"
        with self.assertRaisesRegex(ValueError, "unavailable action"):
            validate_component_config(config)

    def test_generation_includes_runtime_and_scoped_styles_on_both_sides(self):
        with tempfile.TemporaryDirectory() as directory:
            output = generate_component_template(valid_config(), Path(directory))
            front = (output / "front.html").read_text(encoding="utf-8")
            back = (output / "back.html").read_text(encoding="utf-8")
            css = (output / "styling.css").read_text(encoding="utf-8")
            javascript = (output / "javascript.js").read_text(encoding="utf-8")

        self.assertIn("data-atg-categorize", front)
        self.assertIn("data-atg-categorize-reveal", back)
        self.assertIn("data-atg-activity-field=\"Facts\"", front)
        for field_name in ("Facts", "ExtraCategories"):
            template_reference = "{{text:" + field_name + "}}"
            self.assertIn(template_reference, front)
            self.assertIn(template_reference, back)
        for field_name in ("PlaceNames", "CategoryNames"):
            template_reference = "{{" + field_name + "}}"
            self.assertIn(template_reference, front)
            self.assertIn(template_reference, back)
            self.assertNotIn("{{text:" + field_name + "}}", front)
        self.assertIn("data-atg-activity-card-type>{{Card}}", front)
        self.assertIn("data-atg-activity-field=\"ExtraCategories\"", back)
        self.assertIn("AnkiTemplateAttemptPersistence", front)
        self.assertIn("AnkiTemplateAttemptPersistence", back)
        self.assertIn("AnkiTemplateTableTokenizer", javascript)
        self.assertIn("AnkiTemplateActivityUi", front)
        self.assertIn("AnkiTemplateActivityUi", back)
        self.assertIn("activity.overview_toggle", javascript)
        self.assertIn(".atg-activity__option", css)
        self.assertNotIn("__ATG_CARD_SCOPE__", css)


    def test_both_activity_types_bundle_one_shared_attempt_runtime_and_tokenizer(self):
        from anki_template_generator.runtime.bundle import _component_javascript_source

        source = _component_javascript_source(
            None, False, False, None,
            include_activity_runtime=True,
            include_sequence_runtime=True,
        )
        shared = source.index("var api = root.AnkiTemplateAttemptPersistence")
        tokenizer = source.index("var api = root.AnkiTemplateTableTokenizer")
        activity = source.index("var api = root.AnkiTemplateActivityState")
        sequence = source.index("var api = root.AnkiTemplateSequenceState")
        self.assertEqual(source.count("var api = root.AnkiTemplateAttemptPersistence"), 1)
        self.assertEqual(source.count("var api = root.AnkiTemplateTableTokenizer"), 1)
        self.assertLess(shared, tokenizer)
        self.assertLess(tokenizer, activity)
        self.assertLess(shared, sequence)


if __name__ == "__main__":
    unittest.main()
