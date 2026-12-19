"""Tests for paired Sequence Activity components."""
import json
import tempfile
import unittest
from pathlib import Path

import generator


validate_component_config = generator.validate_component_config
generate_component_template = generator.generate_component_template


def valid_config():
    return {
        "schema_version": 3,
        "name": "Sequence Test",
        "field_content": {
            "Clauses": {
                "format": "delimited",
                "shape": "table",
                "row_separator": "\n|",
                "column_separator": "~",
                "columns": [
                    {"name": "position", "type": "number"},
                    {"name": "clause", "type": "text"},
                ],
            }
        },
        "front": [{
            "type": "sequence",
            "id": "sql-clause-order",
            "field": "Clauses",
            "position_column": "position",
            "value_column": "clause",
        }],
        "back": [{"type": "sequence_reveal", "for": "sql-clause-order"}],
        "interaction": {
            "keyboard": [
                {"key": "ArrowUp", "action": "sequence.item_focus_previous", "prevent_default": True},
                {"key": "ArrowDown", "action": "sequence.item_focus_next", "prevent_default": True},
                {"key": "ArrowUp", "shift": True, "action": "sequence.item_move_up", "prevent_default": True},
                {"key": "ArrowDown", "shift": True, "action": "sequence.item_move_down", "prevent_default": True},
            ],
            "user_actions": {
                "2": "sequence.item_focus_previous",
                "3": "sequence.item_focus_next",
                "4": "sequence.item_move_up",
                "5": "sequence.item_move_down",
                "6": "diagnostics.toggle",
            },
        },
    }


class SequenceComponentTests(unittest.TestCase):
    def test_front_back_pair_infers_field_and_injects_front_config(self):
        fields, front, back, _header, interaction = validate_component_config(valid_config())
        self.assertEqual(fields, ["Clauses"])
        self.assertEqual(front[0]["type"], "sequence")
        self.assertEqual(front[0]["field"], "Clauses")
        self.assertEqual(front[0]["position_column"], "position")
        self.assertEqual(back[0]["type"], "sequence_reveal")
        self.assertEqual(back[0]["sequence_config"]["id"], "sql-clause-order")
        self.assertEqual(back[0]["sequence_config"]["field"], "Clauses")
        self.assertEqual(interaction["user_actions"]["4"], "sequence.item_move_up")
        self.assertEqual(valid_config()["schema_version"], 3)

    def test_sequence_requires_exactly_one_paired_back_reveal(self):
        config = valid_config()
        config["back"] = []
        with self.assertRaisesRegex(ValueError, "exactly one sequence_reveal"):
            validate_component_config(config)

        config = valid_config()
        config["back"].append({"type": "sequence_reveal", "for": "sql-clause-order"})
        with self.assertRaisesRegex(ValueError, "exactly one sequence_reveal"):
            validate_component_config(config)

    def test_reveal_must_reference_existing_front_sequence(self):
        config = valid_config()
        config["back"][0]["for"] = "missing-sequence"
        with self.assertRaisesRegex(ValueError, "must reference a Sequence component"):
            validate_component_config(config)

    def test_sequence_front_type_and_id_are_validated(self):
        config = valid_config()
        config["back"] = [{"type": "term", "field": "Clauses"}]
        config["front"][0]["id"] = "Not valid"
        with self.assertRaisesRegex(ValueError, r"front\[0\]\.id.*required"):
            validate_component_config(config)

        config = valid_config()
        config["front"].append(dict(config["front"][0], id="another-sequence"))
        with self.assertRaisesRegex(ValueError, "exactly one component on Front"):
            validate_component_config(config)

    def test_sequence_requires_a_typed_delimited_table(self):
        config = valid_config()
        config["field_content"]["Clauses"] = {
            "format": "delimited", "shape": "list", "separator": "|"
        }
        with self.assertRaisesRegex(ValueError, "shape 'table'"):
            validate_component_config(config)

        config = valid_config()
        config["field_content"]["Clauses"]["format"] = "anki_html"
        with self.assertRaisesRegex(ValueError, r"shape.*single.*document"):
            validate_component_config(config)

    def test_position_and_value_columns_must_exist_and_have_correct_types(self):
        config = valid_config()
        config["front"][0]["position_column"] = "missing"
        with self.assertRaisesRegex(ValueError, "unknown column"):
            validate_component_config(config)

        config = valid_config()
        config["field_content"]["Clauses"]["columns"][0]["type"] = "text"
        with self.assertRaisesRegex(ValueError, "position_column.*numeric"):
            validate_component_config(config)

        config = valid_config()
        config["field_content"]["Clauses"]["columns"][1]["type"] = "number"
        with self.assertRaisesRegex(ValueError, "value_column.*text"):
            validate_component_config(config)

    def test_position_and_value_columns_must_be_distinct(self):
        config = valid_config()
        config["front"][0]["value_column"] = "position"
        with self.assertRaisesRegex(ValueError, "must be different"):
            validate_component_config(config)

    def test_sequence_actions_are_rejected_without_sequence_component(self):
        config = valid_config()
        config["front"] = [{"type": "term", "field": "Term"}]
        config["back"] = [{"type": "term", "field": "Term"}]
        config["field_content"] = {}
        with self.assertRaisesRegex(ValueError, "unavailable action"):
            validate_component_config(config)

    def test_generated_templates_bundle_only_sequence_runtime_and_css(self):
        with tempfile.TemporaryDirectory() as directory:
            output = generate_component_template(valid_config(), Path(directory))
            front = (output / "front.html").read_text(encoding="utf-8")
            back = (output / "back.html").read_text(encoding="utf-8")
            javascript = (output / "javascript.js").read_text(encoding="utf-8")
            css = (output / "styling.css").read_text(encoding="utf-8")

        self.assertIn("data-atg-sequence", front)
        self.assertIn("data-atg-sequence-reveal", back)
        self.assertIn("data-atg-sequence-field=\"Clauses\"", front)
        self.assertIn("{{text:Clauses}}", front)
        self.assertIn("{{text:Clauses}}", back)
        self.assertIn("AnkiTemplateAttemptPersistence", front)
        self.assertIn("AnkiTemplateAttemptPersistence", back)
        self.assertIn("AnkiTemplateTableTokenizer", javascript)
        self.assertIn("AnkiTemplateSequenceUi", front)
        self.assertIn("AnkiTemplateSequenceUi", back)
        self.assertNotIn("AnkiTemplateActivityUi", front)
        self.assertNotIn("AnkiTemplateActivityUi", back)
        self.assertIn("sequence.item_move_up", javascript)
        self.assertIn(".atg-sequence__handle", css)
        self.assertIn("min-height: var(--atg-control-min-height);", css)
        self.assertIn(".atg-sequence__result.is-focused", css)
        self.assertIn("var(--atg-color-active-marker-strong)", css)
        self.assertIn(".atg-sequence__result-scroll-clearance", css)
        self.assertIn("height: 8rem;", css)
        self.assertIn("padding: 0.55rem 0.85rem 0.55rem 0.2rem;", css)
        self.assertNotIn("__ATG_CARD_SCOPE__", css)

    def test_example_config_is_valid(self):
        config_path = (
            Path(__file__).parent / "examples" / "activity_sequence" / "template.json"
        )
        if not config_path.exists():
            self.skipTest("Sequence example is added in the implementation follow-up")
        fields, _front, _back, _header, _interaction = validate_component_config(
            json.loads(config_path.read_text(encoding="utf-8"))
        )
        self.assertEqual(fields, ["Clauses"])


if __name__ == "__main__":
    unittest.main()
