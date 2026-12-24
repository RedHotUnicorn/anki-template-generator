"""Semantic validation tests for Component Mode v4."""

import copy
import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from anki_template_generator.config.component_v4 import (
    validate_component_v4_semantics,
)


EXAMPLES = ROOT / "examples" / "v4"


class ComponentV4SemanticValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.example_dirs = sorted(path for path in EXAMPLES.iterdir() if path.is_dir())
        cls.examples = {
            path.name + ".json": json.loads(
                (path / "template.json").read_text(encoding="utf-8")
            )
            for path in cls.example_dirs
        }

    def config(self, filename):
        return copy.deepcopy(self.examples[filename])

    def assert_invalid(self, config, expected):
        with self.assertRaisesRegex(ValueError, expected):
            validate_component_v4_semantics(config)

    def test_all_canonical_examples_pass_semantic_validation(self):
        for filename, config in self.examples.items():
            with self.subTest(example=filename):
                validate_component_v4_semantics(config)

    def test_every_reference_must_have_a_shape_declaration(self):
        config = self.config("01-vocabulary.json")
        del config["field_content"]["Term"]
        self.assert_invalid(config, "no field_content Shape declaration")

    def test_every_declared_shape_must_be_used(self):
        config = self.config("01-vocabulary.json")
        config["field_content"]["Unused"] = {"shape": "scalar"}
        self.assert_invalid(config, "is declared but never referenced")

    def test_header_field_is_a_real_field_reference(self):
        config = self.config("01-vocabulary.json")
        config["header"] = {
            "items": [{"kind": "field", "field": "Missing Header Field"}]
        }
        self.assert_invalid(config, "no field_content Shape declaration")

    def test_native_cloze_requires_scalar(self):
        config = self.config("07-native-cloze.json")
        config["field_content"]["Text"] = {"shape": "list"}
        self.assert_invalid(config, "requires a scalar field")

    def test_reveal_source_requires_list(self):
        config = self.config("06-reveal.json")
        config["field_content"]["Hints"] = {"shape": "scalar"}
        self.assert_invalid(config, "requires a list field")

    def test_answer_prompt_requires_list_and_regex_source_requires_scalar(self):
        config = self.config("05-answer-regex.json")
        config["field_content"]["Questions"] = {"shape": "scalar"}
        config["field_content"]["AnswerRegex"] = {"shape": "list"}
        message = None
        try:
            validate_component_v4_semantics(config)
        except ValueError as error:
            message = str(error)
        self.assertIsNotNone(message)
        self.assertIn("prompt.source", message)
        self.assertIn("pattern_source", message)

    def test_relation_pools_require_text_id_and_short_columns(self):
        config = self.config("02-relation-select.json")
        config["field_content"]["Prompt"]["columns"][1]["type"] = "number"
        self.assert_invalid(config, "requires column short:text")

    def test_relation_pairs_require_exactly_two_text_columns(self):
        config = self.config("02-relation-select.json")
        config["field_content"]["CorrectRelations"]["columns"].append(
            {"name": "correct", "type": "boolean"}
        )
        self.assert_invalid(config, "exactly source_id:text and target_id:text")

    def test_distractor_pool_is_one_text_id_column(self):
        config = self.config("03-relation-many-to-many.json")
        config["field_content"]["CategoryDistractors"]["columns"].append(
            {"name": "short", "type": "text"}
        )
        self.assert_invalid(config, "one-column table with id:text")

    def test_optional_relation_rich_column_must_be_text(self):
        config = self.config("03-relation-many-to-many.json")
        config["field_content"]["Cities"]["columns"][2]["type"] = "boolean"
        self.assert_invalid(config, "optional 'rich' column must have type text")

    def test_reorder_requires_numeric_position_and_text_value(self):
        config = self.config("04-reorder.json")
        config["field_content"]["Clauses"]["columns"][0]["type"] = "text"
        self.assert_invalid(config, "requires column position:number")

    def test_duplicate_table_columns_are_rejected(self):
        config = self.config("04-reorder.json")
        config["field_content"]["Clauses"]["columns"].append(
            {"name": "value", "type": "text"}
        )
        self.assert_invalid(config, "duplicate column name")

    def test_table_separators_must_not_contain_one_another(self):
        config = self.config("04-reorder.json")
        config["field_content"]["Clauses"]["row_separator"] = "::"
        config["field_content"]["Clauses"]["column_separator"] = ":"
        self.assert_invalid(config, "must not contain one another")

    def test_table_presentation_must_reference_existing_columns(self):
        config = self.config("03-relation-many-to-many.json")
        config["back"].append(
            {
                "kind": "content",
                "source": {"field": "Cities"},
                "role": "context",
                "presentation": {"show_columns": ["missing"]},
            }
        )
        self.assert_invalid(config, "unknown column 'missing'")

    def test_task_result_must_reference_a_front_task(self):
        config = self.config("04-reorder.json")
        config["back"][0]["for"] = "missing-task"
        self.assert_invalid(config, "must reference exactly one task on Front")

    def test_reveal_cannot_have_a_task_result(self):
        config = self.config("06-reveal.json")
        config["back"] = [
            {"kind": "task_result", "for": "progressive-hint"}
        ]
        self.assert_invalid(config, "cannot reference Reveal")

    def test_task_ids_must_be_unique(self):
        config = self.config("04-reorder.json")
        config["front"].append(copy.deepcopy(config["front"][0]))
        self.assert_invalid(config, "duplicates another Front task ID")

    def test_randomized_cloze_requires_a_matching_back_restore(self):
        config = self.config("08-randomized-cloze.json")
        config["back"][0]["source"]["field"] = "MissingVariants"
        self.assert_invalid(config, "no field_content Shape declaration")

    def test_randomized_cloze_front_and_back_must_use_the_same_source(self):
        config = self.config("08-randomized-cloze.json")
        config["field_content"]["OtherVariants"] = {"shape": "list"}
        config["back"][0]["source"]["field"] = "OtherVariants"
        self.assert_invalid(config, "must use the same source field")

    def test_randomized_cloze_requires_one_front_and_one_back_node(self):
        config = self.config("08-randomized-cloze.json")
        config["back"] = []
        self.assert_invalid(config, "must have one Front selector and one Back restore")

    def test_randomized_content_cannot_share_a_task_id(self):
        config = self.config("08-randomized-cloze.json")
        config["front"].append(
            {
                "kind": "task",
                "task": "reveal",
                "id": "randomized-cloze",
                "source": {"field": "ClozeVariants"},
            }
        )
        self.assert_invalid(config, "must not collide with a task ID")

    def test_local_config_field_must_be_separate(self):
        config = self.config("01-vocabulary.json")
        config["local_config"] = {"field": "Term"}
        self.assert_invalid(config, "must be separate from all referenced data fields")

    def test_javascript_path_must_be_relative(self):
        config = self.config("01-vocabulary.json")
        config["javascript"] = "/tmp/card.js"
        self.assert_invalid(config, "must be relative to template.json")

    def test_scalar_content_cannot_use_list_or_table_presentation(self):
        config = self.config("01-vocabulary.json")
        config["back"][0]["source"]["field"] = "Term"
        config["back"][0]["presentation"] = {"mode": "step"}
        self.assert_invalid(config, "list presentation options require a List source")

    def test_unknown_root_properties_are_rejected(self):
        config = self.config("01-vocabulary.json")
        config["experimental"] = True
        self.assert_invalid(config, "root.experimental.*not a supported property")

    def test_unknown_content_properties_are_rejected(self):
        config = self.config("01-vocabulary.json")
        config["front"][0]["font"] = "serif"
        self.assert_invalid(config, "front\\[0\\].font.*not a supported property")

    def test_interaction_user_action_slots_are_validated(self):
        config = self.config("06-reveal.json")
        config["interaction"]["user_actions"]["9"] = "reveal.progressive-hint.next"
        self.assert_invalid(config, "interaction.user_actions.9.*slot must be a string")

    def test_interaction_rejects_unknown_builtin_action_names(self):
        config = self.config("02-relation-select.json")
        config["interaction"]["user_actions"]["7"] = "relation.answer_togle"
        self.assert_invalid(config, "unknown action")

    def test_relation_actions_require_a_relation_task(self):
        config = self.config("01-vocabulary.json")
        config["interaction"]["user_actions"]["2"] = "relation.option_next"
        self.assert_invalid(config, "requires a Relation task on Front")

    def test_reorder_actions_require_a_reorder_task(self):
        config = self.config("01-vocabulary.json")
        config["interaction"]["keyboard"] = [
            {"key": "ArrowUp", "action": "reorder.item_focus_previous"}
        ]
        self.assert_invalid(config, "requires a Reorder task on Front")

    def test_reveal_actions_must_reference_an_existing_reveal_task(self):
        config = self.config("06-reveal.json")
        config["interaction"]["user_actions"]["4"] = "reveal.missing-hint.next"
        self.assert_invalid(config, "references a Reveal task that does not exist on Front")

    def test_custom_action_namespace_remains_available(self):
        config = self.config("01-vocabulary.json")
        config["interaction"]["user_actions"]["5"] = "custom.replayWord"
        validate_component_v4_semantics(config)

    def test_custom_action_requires_a_name(self):
        config = self.config("01-vocabulary.json")
        config["interaction"]["user_actions"]["5"] = "custom."
        self.assert_invalid(config, "custom action requires a non-empty name")

    def test_interaction_keyboard_bindings_reject_unknown_properties(self):
        config = self.config("06-reveal.json")
        config["interaction"]["keyboard"][0]["repeat"] = True
        self.assert_invalid(config, "interaction.keyboard\\[0\\].repeat.*not a supported property")

    def test_header_show_on_rejects_unknown_sides(self):
        config = self.config("01-vocabulary.json")
        config["header"] = {"show_on": ["sideways"]}
        self.assert_invalid(config, "header.show_on.*values must be front or back")



if __name__ == "__main__":
    unittest.main()
