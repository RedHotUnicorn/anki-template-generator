"""Tests for the Component Mode v4 Scalar/List/Table parser."""

from decimal import Decimal
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from anki_template_generator.parsing import (
    ShapeDataError,
    parse_field_value,
    parse_list,
    parse_scalar,
    parse_table,
    validate_relation_data,
    validate_reorder_data,
)


class ScalarParserTests(unittest.TestCase):
    def test_scalar_preserves_html_whitespace_and_delimiters_verbatim(self):
        raw = '  <strong>alpha | beta ~ gamma</strong>  '
        self.assertEqual(parse_scalar(raw, field="Text"), raw)

    def test_scalar_requires_string_input(self):
        with self.assertRaises(ShapeDataError) as caught:
            parse_scalar(None, field="Text")
        self.assertEqual(caught.exception.diagnostics[0].code, "FIELD_VALUE_NOT_TEXT")


class ListParserTests(unittest.TestCase):
    def test_list_splits_records_and_skips_empty_items(self):
        self.assertEqual(parse_list("| Alpha || Beta |"), ["Alpha", "Beta"])

    def test_list_escape_keeps_separator_and_backslash_literal(self):
        self.assertEqual(
            parse_list(r"Alpha\|Beta | Path\\Part"),
            ["Alpha|Beta", "Path\\Part"],
        )

    def test_unknown_escape_sequence_preserves_backslash(self):
        self.assertEqual(parse_list(r"Alpha\q|Beta"), [r"Alpha\q", "Beta"])

    def test_separator_inside_quoted_html_attribute_is_literal(self):
        self.assertEqual(
            parse_list('<img src="map.png" alt="A|B"> | Next'),
            ['<img src="map.png" alt="A|B">', "Next"],
        )

    def test_separator_inside_html_comment_is_literal(self):
        self.assertEqual(
            parse_list("<!-- A|B --> | Next"),
            ["<!-- A|B -->", "Next"],
        )

    def test_open_html_element_is_closed_and_reopened_at_split(self):
        self.assertEqual(
            parse_list("<strong>A|B</strong>"),
            ["<strong>A</strong>", "<strong>B</strong>"],
        )

    def test_escaped_separator_inside_html_text_does_not_split(self):
        self.assertEqual(
            parse_list(r"<strong>A\|B</strong> | Next"),
            ["<strong>A|B</strong>", "Next"],
        )

    def test_void_and_self_closing_tags_do_not_enter_open_tag_stack(self):
        self.assertEqual(
            parse_list('<br/>|<img src="x">|Next'),
            ["<br/>", '<img src="x">', "Next"],
        )

    def test_multi_character_separator_and_invalid_separator(self):
        self.assertEqual(parse_list(r"A\::B::C", separator="::"), ["A::B", "C"])
        with self.assertRaises(ShapeDataError):
            parse_list("A|B", separator="")


class TableParserTests(unittest.TestCase):
    TWO_COLUMNS = {
        "shape": "table",
        "columns": [
            {"name": "left"},
            {"name": "right"},
        ],
    }

    def test_table_parses_rows_and_columns(self):
        self.assertEqual(
            parse_table("| alpha ~ first\n| beta ~ second", self.TWO_COLUMNS),
            [
                {"left": "alpha", "right": "first"},
                {"left": "beta", "right": "second"},
            ],
        )

    def test_initial_row_marker_is_optional(self):
        self.assertEqual(
            parse_table("alpha ~ first\n| beta ~ second", self.TWO_COLUMNS),
            [
                {"left": "alpha", "right": "first"},
                {"left": "beta", "right": "second"},
            ],
        )

    def test_table_normalizes_line_endings_and_ignores_blank_rows(self):
        self.assertEqual(
            parse_table(
                "\r\n| alpha ~ first\r\n\r\n| beta ~ second\r",
                self.TWO_COLUMNS,
            ),
            [
                {"left": "alpha", "right": "first"},
                {"left": "beta", "right": "second"},
            ],
        )

    def test_escaped_column_separator_and_backslash_are_literal(self):
        self.assertEqual(
            parse_table(r"| a\~b ~ x\\y", self.TWO_COLUMNS),
            [{"left": "a~b", "right": "x\\y"}],
        )

    def test_escaped_row_separator_is_literal_inside_cell(self):
        raw = "| one ~ part\\\n|inside\n| two ~ value"
        self.assertEqual(
            parse_table(raw, self.TWO_COLUMNS),
            [
                {"left": "one", "right": "part\n|inside"},
                {"left": "two", "right": "value"},
            ],
        )

    def test_unknown_escape_sequence_preserves_backslash(self):
        self.assertEqual(
            parse_table(r"| a\q ~ b", self.TWO_COLUMNS),
            [{"left": r"a\q", "right": "b"}],
        )

    def test_single_column_table_is_supported(self):
        descriptor = {"shape": "table", "columns": [{"name": "id"}]}
        self.assertEqual(
            parse_table("a\\~b\n| c", descriptor),
            [{"id": "a~b"}, {"id": "c"}],
        )

    def test_row_width_must_match_declared_columns(self):
        with self.assertRaises(ShapeDataError) as caught:
            parse_table("| only-one-cell", self.TWO_COLUMNS)
        self.assertEqual(caught.exception.diagnostics[0].code, "TABLE_ROW_WIDTH")
        self.assertEqual(caught.exception.diagnostics[0].row, 1)

    def test_invalid_boolean_and_number_are_reported_with_row_context(self):
        descriptor = {
            "shape": "table",
            "columns": [
                {"name": "enabled", "type": "boolean"},
                {"name": "score", "type": "number"},
            ],
        }
        with self.assertRaises(ShapeDataError) as caught:
            parse_table("| maybe ~ NaN", descriptor, field="Typed")
        self.assertEqual(
            {item.code for item in caught.exception.diagnostics},
            {"TABLE_BOOLEAN_INVALID", "TABLE_NUMBER_INVALID"},
        )
        self.assertTrue(all(item.field == "Typed" and item.row == 1
                            for item in caught.exception.diagnostics))

    def test_boolean_and_number_values_are_typed(self):
        descriptor = {
            "shape": "table",
            "columns": [
                {"name": "enabled", "type": "boolean"},
                {"name": "score", "type": "number"},
            ],
        }
        self.assertEqual(
            parse_table("| TRUE ~ 1.250e2\n| false ~ -3", descriptor),
            [
                {"enabled": True, "score": Decimal("1.250e2")},
                {"enabled": False, "score": Decimal("-3")},
            ],
        )

    def test_number_parser_rejects_non_finite_and_non_numeric_tokens(self):
        descriptor = {
            "shape": "table",
            "columns": [{"name": "value", "type": "number"}],
        }
        for token in ("NaN", "Infinity", "-inf", "1_000", "2px"):
            with self.subTest(token=token):
                with self.assertRaises(ShapeDataError):
                    parse_table("| " + token, descriptor)

    def test_parser_rejects_duplicate_columns_and_overlapping_separators(self):
        duplicate = {
            "shape": "table",
            "columns": [{"name": "id"}, {"name": "id"}],
        }
        with self.assertRaises(ShapeDataError) as caught:
            parse_table("| a ~ b", duplicate)
        self.assertEqual(caught.exception.diagnostics[0].code, "TABLE_COLUMN_DUPLICATE")

        overlap = {
            "shape": "table",
            "row_separator": "::",
            "column_separator": ":",
            "columns": [{"name": "id"}],
        }
        with self.assertRaises(ShapeDataError) as caught:
            parse_table("a", overlap)
        self.assertEqual(caught.exception.diagnostics[0].code, "TABLE_SEPARATORS_OVERLAP")

    def test_dispatcher_uses_declared_shape(self):
        self.assertEqual(parse_field_value(" raw ", {"shape": "scalar"}), " raw ")
        self.assertEqual(parse_field_value(" A | B ", {"shape": "list"}), ["A", "B"])
        self.assertEqual(
            parse_field_value(
                "| a ~ b",
                {"shape": "table", "columns": [{"name": "left"}, {"name": "right"}]},
            ),
            [{"left": "a", "right": "b"}],
        )


class RelationDataValidationTests(unittest.TestCase):
    def setUp(self):
        self.sources = [
            {"id": "s1", "short": "Source one"},
            {"id": "s2", "short": "Source two"},
        ]
        self.targets = [
            {"id": "t1", "short": "Target one"},
            {"id": "t2", "short": "Target two"},
        ]

    def test_relation_accepts_many_to_many_pairs(self):
        expected = [
            {"source_id": "s1", "target_id": "t1"},
            {"source_id": "s1", "target_id": "t2"},
            {"source_id": "s2", "target_id": "t1"},
        ]
        self.assertEqual(
            validate_relation_data(self.sources, self.targets, expected),
            (("s1", "t1"), ("s1", "t2"), ("s2", "t1")),
        )

    def test_duplicate_source_and_target_ids_are_rejected(self):
        sources = self.sources + [{"id": "s1", "short": "Duplicate"}]
        targets = self.targets + [{"id": "t2", "short": "Duplicate"}]
        with self.assertRaises(ShapeDataError) as caught:
            validate_relation_data(sources, targets, [])
        self.assertEqual(
            {item.code for item in caught.exception.diagnostics},
            {"RELATION_SOURCE_ID_DUPLICATE", "RELATION_TARGET_ID_DUPLICATE"},
        )

    def test_empty_pool_id_and_short_display_are_rejected(self):
        sources = [{"id": "", "short": ""}]
        with self.assertRaises(ShapeDataError) as caught:
            validate_relation_data(sources, self.targets, [])
        self.assertEqual(
            {item.code for item in caught.exception.diagnostics},
            {"RELATION_SOURCE_ID_EMPTY", "RELATION_SOURCE_SHORT_EMPTY"},
        )

    def test_unresolved_and_duplicate_expected_pairs_are_rejected(self):
        expected = [
            {"source_id": "missing", "target_id": "t1"},
            {"source_id": "s1", "target_id": "missing"},
            {"source_id": "s1", "target_id": "t1"},
            {"source_id": "s1", "target_id": "t1"},
        ]
        with self.assertRaises(ShapeDataError) as caught:
            validate_relation_data(self.sources, self.targets, expected)
        codes = {item.code for item in caught.exception.diagnostics}
        self.assertIn("RELATION_SOURCE_ID_UNRESOLVED", codes)
        self.assertIn("RELATION_TARGET_ID_UNRESOLVED", codes)
        self.assertIn("RELATION_PAIR_DUPLICATE", codes)


class ReorderDataValidationTests(unittest.TestCase):
    def test_reorder_returns_rows_in_canonical_numeric_order(self):
        rows = [
            {"position": Decimal("20"), "value": "second"},
            {"position": Decimal("-1"), "value": "first"},
            {"position": Decimal("3.5"), "value": "third"},
        ]
        result = validate_reorder_data(rows)
        self.assertEqual(
            [row["value"] for row in result],
            ["first", "third", "second"],
        )

    def test_reorder_rejects_duplicate_numeric_positions(self):
        rows = [
            {"position": Decimal("1"), "value": "first"},
            {"position": Decimal("1.0"), "value": "duplicate"},
        ]
        with self.assertRaises(ShapeDataError) as caught:
            validate_reorder_data(rows)
        self.assertEqual(
            caught.exception.diagnostics[0].code,
            "REORDER_POSITION_DUPLICATE",
        )


    def test_reorder_requires_text_value(self):
        rows = [{"position": Decimal("1"), "value": 123}]
        with self.assertRaises(ShapeDataError) as caught:
            validate_reorder_data(rows)
        self.assertEqual(
            caught.exception.diagnostics[0].code,
            "REORDER_VALUE_INVALID",
        )

    def test_reorder_rejects_non_finite_positions(self):
        rows = [{"position": Decimal("NaN"), "value": "bad"}]
        with self.assertRaises(ShapeDataError) as caught:
            validate_reorder_data(rows)
        self.assertEqual(
            caught.exception.diagnostics[0].code,
            "REORDER_POSITION_INVALID",
        )


if __name__ == "__main__":
    unittest.main()
