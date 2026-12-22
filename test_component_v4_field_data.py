"""Tests for the Component Mode v4 normalized field model and CardConfig."""

from decimal import Decimal
import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from anki_template_generator.config.card_config_v4 import (
    CardConfigResolver,
    resolve_card_config,
)
from anki_template_generator.field_data import (
    NormalizedList,
    NormalizedScalar,
    NormalizedTable,
    normalize_card_fields,
    normalize_field_value,
)


class CardConfigResolverTests(unittest.TestCase):
    def setUp(self):
        self.template_fields = {
            "Term": {"shape": "scalar"},
            "Examples": {"shape": "list", "separator": "|"},
            "Choices": {
                "shape": "table",
                "columns": [
                    {"name": "id"},
                    {"name": "short"},
                ],
            },
        }
        self.resolver = CardConfigResolver()

    def test_missing_or_empty_card_config_keeps_template_defaults(self):
        for raw in (None, "", "   ", "{}"):
            with self.subTest(raw=raw):
                result = self.resolver.resolve(self.template_fields, raw)
                self.assertEqual(result.field_content["Examples"]["separator"], "|")
                self.assertEqual(
                    result.field_content["Choices"].get("row_separator", "\n|"),
                    "\n|",
                )
                self.assertEqual(result.diagnostics, ())

    def test_list_separator_override_is_applied(self):
        result = self.resolver.resolve(
            self.template_fields,
            json.dumps({"fields": {"Examples": {"separator": "~~"}}}),
        )
        self.assertEqual(result.field_content["Examples"]["separator"], "~~")
        self.assertEqual(result.diagnostics, ())

    def test_table_partial_override_uses_default_for_unset_separator(self):
        result = self.resolver.resolve(
            self.template_fields,
            json.dumps({"fields": {"Choices": {"column_separator": "::"}}}),
        )
        descriptor = result.field_content["Choices"]
        self.assertEqual(descriptor.get("row_separator", "\n|"), "\n|")
        self.assertEqual(descriptor.get("column_separator", "~"), "::")
        self.assertEqual(result.diagnostics, ())

    def test_multiple_valid_field_overrides_are_independent(self):
        raw = {
            "fields": {
                "Examples": {"separator": "~~"},
                "Choices": {"row_separator": "\n#", "column_separator": "::"},
            }
        }
        result = self.resolver.resolve(self.template_fields, json.dumps(raw))
        self.assertEqual(result.field_content["Examples"]["separator"], "~~")
        self.assertEqual(result.field_content["Choices"]["row_separator"], "\n#")
        self.assertEqual(result.field_content["Choices"]["column_separator"], "::")
        self.assertEqual(result.diagnostics, ())

    def test_invalid_json_falls_back_to_all_template_defaults(self):
        result = self.resolver.resolve(self.template_fields, '{"fields":')
        self.assertEqual(result.field_content["Examples"]["separator"], "|")
        self.assertEqual(result.diagnostics[0].code, "CARD_CONFIG_JSON_INVALID")

    def test_non_object_json_root_falls_back_to_template_defaults(self):
        result = self.resolver.resolve(self.template_fields, '["Examples"]')
        self.assertEqual(result.field_content["Examples"]["separator"], "|")
        self.assertEqual(result.diagnostics[0].code, "CARD_CONFIG_ROOT_INVALID")

    def test_card_config_value_must_be_json_text(self):
        result = self.resolver.resolve(self.template_fields, {"fields": {}})
        self.assertEqual(result.field_content["Examples"]["separator"], "|")
        self.assertEqual(result.diagnostics[0].code, "CARD_CONFIG_VALUE_INVALID")

    def test_unknown_root_key_is_ignored_without_discarding_valid_fields(self):
        raw = {"theme": "other", "fields": {"Examples": {"separator": "~~"}}}
        result = self.resolver.resolve(self.template_fields, json.dumps(raw))
        self.assertEqual(result.field_content["Examples"]["separator"], "~~")
        self.assertIn(
            "CARD_CONFIG_ROOT_KEY_UNSUPPORTED",
            {item.code for item in result.diagnostics},
        )

    def test_unknown_field_override_is_ignored_without_affecting_known_fields(self):
        raw = {
            "fields": {
                "Missing": {"separator": "??"},
                "Examples": {"separator": "~~"},
            }
        }
        result = self.resolver.resolve(self.template_fields, json.dumps(raw))
        self.assertEqual(result.field_content["Examples"]["separator"], "~~")
        self.assertIn(
            "CARD_CONFIG_FIELD_UNKNOWN",
            {item.code for item in result.diagnostics},
        )

    def test_invalid_field_entry_is_discarded_atomically(self):
        raw = {
            "fields": {
                "Examples": {"separator": "~~", "font_size": "large"},
            }
        }
        result = self.resolver.resolve(self.template_fields, json.dumps(raw))
        self.assertEqual(result.field_content["Examples"]["separator"], "|")
        diagnostic = next(
            item for item in result.diagnostics
            if item.code == "CARD_CONFIG_OVERRIDE_UNSUPPORTED"
        )
        self.assertEqual(diagnostic.field, "Examples")

    def test_empty_separator_is_rejected(self):
        raw = {"fields": {"Examples": {"separator": ""}}}
        result = self.resolver.resolve(self.template_fields, json.dumps(raw))
        self.assertEqual(result.field_content["Examples"]["separator"], "|")
        self.assertIn(
            "CARD_CONFIG_SEPARATOR_INVALID",
            {item.code for item in result.diagnostics},
        )

    def test_overlapping_table_separators_discard_the_whole_table_override(self):
        raw = {"fields": {"Choices": {"row_separator": "~|" }}}
        result = self.resolver.resolve(self.template_fields, json.dumps(raw))
        descriptor = result.field_content["Choices"]
        self.assertNotIn("row_separator", descriptor)
        self.assertEqual(descriptor.get("column_separator", "~"), "~")
        self.assertIn(
            "CARD_CONFIG_TABLE_SEPARATORS_OVERLAP",
            {item.code for item in result.diagnostics},
        )

    def test_card_config_cannot_change_shape_or_columns(self):
        raw = {
            "fields": {
                "Choices": {
                    "shape": "list",
                    "columns": [{"name": "changed"}],
                }
            }
        }
        result = resolve_card_config(self.template_fields, json.dumps(raw))
        self.assertEqual(result.field_content["Choices"]["shape"], "table")
        self.assertEqual(
            [column["name"] for column in result.field_content["Choices"]["columns"]],
            ["id", "short"],
        )
        self.assertEqual(
            result.diagnostics[0].code,
            "CARD_CONFIG_OVERRIDE_UNSUPPORTED",
        )

    def test_scalar_field_does_not_accept_parser_separator_overrides(self):
        raw = {"fields": {"Term": {"separator": "~~"}}}
        result = self.resolver.resolve(self.template_fields, json.dumps(raw))
        self.assertEqual(result.field_content["Term"]["shape"], "scalar")
        self.assertIn(
            "CARD_CONFIG_OVERRIDE_UNSUPPORTED",
            {item.code for item in result.diagnostics},
        )

    def test_non_object_fields_container_is_ignored(self):
        result = self.resolver.resolve(
            self.template_fields,
            json.dumps({"fields": ["Examples"]}),
        )
        self.assertEqual(result.field_content["Examples"]["separator"], "|")
        self.assertIn(
            "CARD_CONFIG_FIELDS_INVALID",
            {item.code for item in result.diagnostics},
        )

    def test_nonempty_component_overrides_are_not_part_of_the_current_v4_contract(self):
        result = self.resolver.resolve(
            self.template_fields,
            json.dumps({"components": {"vocabulary": {"font_size": "large"}}}),
        )
        self.assertIn(
            "CARD_CONFIG_COMPONENT_OVERRIDES_UNSUPPORTED",
            {item.code for item in result.diagnostics},
        )
        self.assertEqual(result.field_content["Term"]["shape"], "scalar")

    def test_component_override_container_must_be_an_object(self):
        result = self.resolver.resolve(
            self.template_fields,
            json.dumps({"components": []}),
        )
        self.assertIn(
            "CARD_CONFIG_COMPONENTS_INVALID",
            {item.code for item in result.diagnostics},
        )

    def test_resolution_does_not_mutate_template_descriptors(self):
        original_columns = list(self.template_fields["Choices"]["columns"])
        self.resolver.resolve(
            self.template_fields,
            json.dumps({
                "fields": {
                    "Examples": {"separator": "~~"},
                    "Choices": {"column_separator": "::"},
                }
            }),
        )
        self.assertEqual(self.template_fields["Examples"]["separator"], "|")
        self.assertEqual(self.template_fields["Choices"]["columns"], original_columns)

    def test_resolved_descriptors_are_read_only_at_the_top_level(self):
        result = self.resolver.resolve(self.template_fields)
        with self.assertRaises(TypeError):
            result.field_content["Examples"] = {"shape": "scalar"}
        with self.assertRaises(TypeError):
            result.field_content["Examples"]["separator"] = "~~"


class NormalizedFieldDataTests(unittest.TestCase):
    def test_normalizes_scalar_list_and_table_to_distinct_models(self):
        fields = normalize_card_fields(
            {
                "Term": "  word | stays scalar  ",
                "Examples": "first | second",
                "Metadata": "| active ~ true ~ 12.50",
            },
            {
                "Term": {"shape": "scalar"},
                "Examples": {"shape": "list"},
                "Metadata": {
                    "shape": "table",
                    "columns": [
                        {"name": "key"},
                        {"name": "enabled", "type": "boolean"},
                        {"name": "score", "type": "number"},
                    ],
                },
            },
        )
        self.assertIsInstance(fields["Term"], NormalizedScalar)
        self.assertEqual(fields["Term"].value, "  word | stays scalar  ")
        self.assertIsInstance(fields["Examples"], NormalizedList)
        self.assertEqual(fields["Examples"].items, ("first", "second"))
        self.assertIsInstance(fields["Metadata"], NormalizedTable)

    def test_normalized_table_exposes_column_metadata_and_typed_rows(self):
        value = normalize_field_value(
            "Metadata",
            "| active ~ true ~ 12.50",
            {
                "shape": "table",
                "columns": [
                    {"name": "key"},
                    {"name": "enabled", "type": "boolean"},
                    {"name": "score", "type": "number"},
                ],
            },
        )
        self.assertEqual(
            value.columns,
            (
                # Column types are retained alongside values for consumers.
                type(value.columns[0])("key", "text"),
                type(value.columns[1])("enabled", "boolean"),
                type(value.columns[2])("score", "number"),
            ),
        )
        self.assertEqual(value.rows[0]["enabled"], True)
        self.assertEqual(value.rows[0]["score"], Decimal("12.50"))

    def test_card_config_separator_override_is_applied_before_list_parsing(self):
        data = normalize_card_fields(
            {"Examples": "first~~second"},
            {"Examples": {"shape": "list", "separator": "|"}},
            json.dumps({"fields": {"Examples": {"separator": "~~"}}}),
        )
        self.assertEqual(data["Examples"].items, ("first", "second"))
        self.assertEqual(data["Examples"].separator, "~~")
        self.assertEqual(data.diagnostics, ())

    def test_card_config_table_override_is_applied_before_table_parsing(self):
        data = normalize_card_fields(
            {"Choices": "a::Alpha\n#b::Beta"},
            {
                "Choices": {
                    "shape": "table",
                    "row_separator": "\n|",
                    "column_separator": "~",
                    "columns": [{"name": "id"}, {"name": "short"}],
                }
            },
            json.dumps({
                "fields": {
                    "Choices": {
                        "row_separator": "\n#",
                        "column_separator": "::",
                    }
                }
            }),
        )
        self.assertEqual(
            [row["id"] for row in data["Choices"].rows],
            ["a", "b"],
        )
        self.assertEqual(data["Choices"].row_separator, "\n#")
        self.assertEqual(data["Choices"].column_separator, "::")

    def test_invalid_card_config_falls_back_and_records_diagnostic(self):
        data = normalize_card_fields(
            {"Examples": "first|second"},
            {"Examples": {"shape": "list", "separator": "~~"}},
            '{"fields":',
        )
        self.assertEqual(data["Examples"].items, ("first|second",))
        self.assertEqual(data["Examples"].separator, "~~")
        self.assertIn(
            "CARD_CONFIG_JSON_INVALID",
            {item.code for item in data.diagnostics},
        )

    def test_missing_raw_field_is_normalized_as_empty(self):
        data = normalize_card_fields(
            {},
            {
                "Term": {"shape": "scalar"},
                "Examples": {"shape": "list"},
                "Choices": {
                    "shape": "table",
                    "columns": [{"name": "id"}],
                },
            },
        )
        self.assertEqual(data["Term"].value, "")
        self.assertEqual(data["Examples"].items, ())
        self.assertEqual(data["Choices"].rows, ())

    def test_invalid_field_data_does_not_hide_other_valid_fields(self):
        data = normalize_card_fields(
            {
                "Good": "valid",
                "Bad": "| only-one",
            },
            {
                "Good": {"shape": "scalar"},
                "Bad": {
                    "shape": "table",
                    "columns": [{"name": "left"}, {"name": "right"}],
                },
            },
        )
        self.assertEqual(data["Good"].value, "valid")
        self.assertNotIn("Bad", data)
        self.assertIn(
            "TABLE_ROW_WIDTH",
            {item.code for item in data.diagnostics},
        )

    def test_normalized_field_map_and_table_rows_are_read_only(self):
        data = normalize_card_fields(
            {"Choices": "| one ~ First"},
            {
                "Choices": {
                    "shape": "table",
                    "columns": [{"name": "id"}, {"name": "short"}],
                }
            },
        )
        with self.assertRaises(TypeError):
            data.fields["Other"] = data["Choices"]
        with self.assertRaises(TypeError):
            data["Choices"].rows[0]["id"] = "changed"


if __name__ == "__main__":
    unittest.main()
