"""Contract checks for the machine-readable Component Mode v4 schema."""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCHEMA_PATH = ROOT / "schemas" / "component-v4.schema.json"
EXAMPLES_DIR = ROOT / "examples" / "v4"


class ComponentV4SchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        cls.example_dirs = sorted(path for path in EXAMPLES_DIR.iterdir() if path.is_dir())
        cls.examples = {
            path.name: json.loads((path / "template.json").read_text(encoding="utf-8"))
            for path in cls.example_dirs
        }

    def test_schema_is_draft_2020_12_and_requires_v4_envelope(self):
        self.assertEqual(
            self.schema["$schema"],
            "https://json-schema.org/draft/2020-12/schema",
        )
        self.assertEqual(
            self.schema["required"],
            ["schema_version", "name", "front", "back"],
        )
        self.assertEqual(
            self.schema["properties"]["schema_version"]["const"],
            4,
        )
        self.assertFalse(self.schema["additionalProperties"])

    def test_v4_does_not_reintroduce_v3_root_options(self):
        properties = self.schema["properties"]
        self.assertNotIn("theme", properties)
        self.assertNotIn("fields", properties)

    def test_table_shape_accepts_single_column_tables(self):
        table = self.schema["$defs"]["tableShape"]
        self.assertEqual(table["properties"]["shape"]["const"], "table")
        self.assertEqual(table["properties"]["columns"]["minItems"], 1)

    def test_names_and_field_references_reject_template_injection_and_paths(self):
        name_pattern = re.compile(self.schema["properties"]["name"]["pattern"])
        field_pattern = re.compile(self.schema["$defs"]["fieldName"]["pattern"])

        for valid_name in ("Vocabulary", "SQL Clause Order", "Basic_Text"):
            with self.subTest(valid_name=valid_name):
                self.assertRegex(valid_name, name_pattern)

        for invalid_name in (".", "..", "../outside", "folder/name", r"folder\name"):
            with self.subTest(invalid_name=invalid_name):
                self.assertIsNone(name_pattern.fullmatch(invalid_name))

        for valid_field in ("Term", "City Categories", "CardConfig"):
            with self.subTest(valid_field=valid_field):
                self.assertRegex(valid_field, field_pattern)

        for invalid_field in ("{{Term}}", "Field<Name", "Field>name", "Field\nName"):
            with self.subTest(invalid_field=invalid_field):
                self.assertIsNone(field_pattern.fullmatch(invalid_field))

    def test_presentation_schema_keeps_limit_and_expand_options_separate(self):
        rules = self.schema["$defs"]["presentation"]["allOf"]
        limit_rules = [
            rule for rule in rules
            if rule.get("if", {}).get("properties", {}).get("mode", {}).get("const") == "limit"
        ]
        self.assertTrue(limit_rules)
        self.assertIn("limit", limit_rules[0]["then"]["required"])

        random_one_rules = [
            rule for rule in rules
            if rule.get("if", {}).get("properties", {}).get("select", {}).get("const") == "random_one"
        ]
        self.assertEqual(len(random_one_rules), 1)
        self.assertNotIn("mode", random_one_rules[0]["then"].get("required", []))
        self.assertIn("restore_on", random_one_rules[0]["then"]["required"])

        content_rules = self.schema["$defs"]["contentNode"]["allOf"]
        self.assertEqual(len(content_rules), 1)
        self.assertIn("id", content_rules[0]["then"]["required"])

    def test_relation_is_the_only_linking_task(self):
        relation = self.schema["$defs"]["relationTask"]
        self.assertEqual(relation["properties"]["task"]["const"], "relation")
        self.assertIn("source_pool", relation["required"])
        self.assertIn("target_pool", relation["required"])
        self.assertIn("expected_relations", relation["required"])
        self.assertNotIn("selection", relation["properties"])
        self.assertNotIn("cardinality", relation["properties"])

        task_refs = {
            alternative["$ref"].rsplit("/", 1)[-1]
            for alternative in self.schema["$defs"]["taskNode"]["oneOf"]
        }
        self.assertEqual(
            task_refs,
            {"relationTask", "reorderTask", "answerTask", "revealTask"},
        )

    def test_examples_are_v4_and_use_kind_discriminator(self):
        self.assertEqual(len(self.examples), 8)
        for filename, config in self.examples.items():
            with self.subTest(filename=filename):
                self.assertEqual(config["schema_version"], 4)
                self.assertNotIn("theme", config)
                self.assertNotIn("fields", config)
                for side in ("front", "back"):
                    self.assertIsInstance(config[side], list)
                    for node in config[side]:
                        self.assertIn("kind", node)
                        self.assertNotIn("type", node)

    def test_select_and_multi_source_examples_share_relation_task(self):
        select = self.examples["02-relation-select"]
        multiple = self.examples["03-relation-many-to-many"]
        self.assertEqual(select["front"][0]["task"], "relation")
        self.assertEqual(multiple["front"][0]["task"], "relation")
        self.assertEqual(
            select["front"][0]["source_pool"]["field"],
            "Prompt",
        )
        self.assertEqual(
            multiple["front"][0]["source_pool"]["field"],
            "Cities",
        )

    def test_every_example_has_matching_raw_note_field_values(self):
        for example_dir in self.example_dirs:
            with self.subTest(example=example_dir.name):
                config = json.loads(
                    (example_dir / "template.json").read_text(encoding="utf-8")
                )
                values = json.loads(
                    (example_dir / "note-fields.json").read_text(encoding="utf-8")
                )
                self.assertEqual(set(values), set(config.get("field_content", {})))
                self.assertTrue(all(isinstance(value, str) for value in values.values()))

    def test_vocabulary_example_restores_audio_list_and_section_bindings(self):
        interaction = self.examples["01-vocabulary"]["interaction"]
        keyboard = {
            (binding["key"], binding.get("shift", False)): binding["action"]
            for binding in interaction["keyboard"]
        }
        self.assertEqual(keyboard, {
            ("ArrowLeft", False): "list.active.previous",
            ("ArrowRight", False): "list.active.next",
            ("ArrowUp", True): "card.section_previous",
            ("ArrowDown", True): "card.section_next",
            ("r", False): "audio.replay",
            ("p", False): "audio.replay",
        })
        self.assertTrue(all(
            binding["prevent_default"]
            for binding in interaction["keyboard"][:5]
        ))
        self.assertEqual(interaction["user_actions"], {
            "1": "audio.replay",
            "2": "card.section_previous",
            "3": "card.section_next",
            "4": "list.active.previous",
            "5": "list.active.next",
            "6": "diagnostics.toggle",
        })

    def test_relation_select_binds_only_single_prompt_controls(self):
        self.assertEqual(
            self.examples["02-relation-select"]["interaction"]["user_actions"],
            {
                "2": "relation.option_previous",
                "3": "relation.option_next",
                "6": "diagnostics.toggle",
                "7": "relation.answer_toggle",
            },
        )

    def test_relation_many_to_many_maps_all_relation_controls(self):
        self.assertEqual(
            self.examples["03-relation-many-to-many"]["interaction"]["user_actions"],
            {
                "2": "relation.option_previous",
                "3": "relation.option_next",
                "4": "relation.question_previous",
                "5": "relation.question_next",
                "6": "diagnostics.toggle",
                "7": "relation.answer_toggle",
                "8": "relation.overview_toggle",
            },
        )

    def test_reorder_example_keeps_keyboard_focus_and_move_actions_separate(self):
        interaction = self.examples["04-reorder"]["interaction"]
        actions = interaction["user_actions"]
        self.assertEqual(actions, {
            "2": "reorder.item_focus_previous",
            "3": "reorder.item_focus_next",
            "4": "reorder.item_move_up",
            "5": "reorder.item_move_down",
            "6": "diagnostics.toggle",
        })
        self.assertEqual(interaction["keyboard"], [
            {
                "key": "ArrowUp",
                "action": "reorder.item_focus_previous",
                "prevent_default": True,
            },
            {
                "key": "ArrowDown",
                "action": "reorder.item_focus_next",
                "prevent_default": True,
            },
            {
                "key": "ArrowUp",
                "shift": True,
                "action": "reorder.item_move_up",
                "prevent_default": True,
            },
            {
                "key": "ArrowDown",
                "shift": True,
                "action": "reorder.item_move_down",
                "prevent_default": True,
            },
        ])

    def test_reveal_example_binds_task_navigation_and_diagnostics(self):
        interaction = self.examples["06-reveal"]["interaction"]
        self.assertEqual(
            interaction["keyboard"],
            [
                {
                    "key": "ArrowRight",
                    "action": "reveal.progressive-hint.next",
                    "prevent_default": True,
                },
                {
                    "key": "ArrowLeft",
                    "action": "reveal.progressive-hint.previous",
                    "prevent_default": True,
                },
            ],
        )
        self.assertEqual(interaction["user_actions"], {
            "4": "reveal.progressive-hint.previous",
            "5": "reveal.progressive-hint.next",
            "6": "diagnostics.toggle",
        })

    def test_v4_examples_do_not_use_legacy_collection_or_task_names(self):
        forbidden_tasks = {"collection", "select", "categorize"}
        for filename, config in self.examples.items():
            with self.subTest(filename=filename):
                for side in ("front", "back"):
                    for node in config[side]:
                        if node.get("kind") == "task":
                            self.assertNotIn(node.get("task"), forbidden_tasks)


from jsonschema import Draft202012Validator


class ComponentV4JsonSchemaValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        cls.validator = Draft202012Validator(cls.schema)
        cls.example_dirs = sorted(path for path in EXAMPLES_DIR.iterdir() if path.is_dir())

    def test_schema_is_valid_against_its_meta_schema(self):
        Draft202012Validator.check_schema(self.schema)

    def test_all_canonical_examples_validate(self):
        for example_dir in self.example_dirs:
            path = example_dir / "template.json"
            with self.subTest(example=example_dir.name):
                config = json.loads(path.read_text(encoding="utf-8"))
                errors = sorted(
                    self.validator.iter_errors(config),
                    key=lambda error: list(error.absolute_path),
                )
                self.assertEqual(
                    errors,
                    [],
                    "\\n".join(error.message for error in errors),
                )


class ComponentV4AnswerResponseSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from jsonschema import Draft202012Validator
        cls.validator = Draft202012Validator(
            json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        )
        cls.example = json.loads(
            (EXAMPLES_DIR / "05-answer-regex" / "template.json").read_text(
                encoding="utf-8"
            )
        )

    def test_answer_response_accepts_optional_label_and_placeholder(self):
        config = json.loads(json.dumps(self.example))
        config["front"][0]["response"] = {
            "kind": "text",
            "placeholder": "Enter answer",
            "label": "Answer",
            "show_label": True,
        }
        self.assertEqual(list(self.validator.iter_errors(config)), [])

    def test_answer_response_rejects_invalid_show_label_type(self):
        config = json.loads(json.dumps(self.example))
        config["front"][0]["response"]["show_label"] = "yes"
        errors = list(self.validator.iter_errors(config))
        self.assertTrue(errors, "A string show_label value must violate the boolean schema.")


if __name__ == "__main__":
    unittest.main()
