"""Node-backed tests for Sequence table parsing and initial ordering."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
TOKENIZER = (\n    ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "table_tokenizer.js"\n)

RUNTIME = (
    ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "sequence.js"
)


@unittest.skipUnless(shutil.which("node"), "Node.js is required for Sequence runtime tests")
class SequenceParserTests(unittest.TestCase):
    def run_runtime(self, payload):
        script = r"""
const fs = require("fs");
global.window = {};
eval(fs.readFileSync(process.argv[1], "utf8"));
eval(fs.readFileSync(process.argv[2], "utf8"));
const api = window.AnkiTemplateSequence;
const input = JSON.parse(fs.readFileSync(0, "utf8"));
let result;
if (input.action === "shuffle") {
  let index = 0;
  const values = input.random_values || [0];
  result = api.shuffleIds(input.ids, () => values[index++ % values.length]);
} else {
  result = api.parse(input.raw, input.config);
}
process.stdout.write(JSON.stringify(result));
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(TOKENIZER), str(RUNTIME)],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout)

    @staticmethod
    def config():
        return {
            "position_column": "position",
            "value_column": "clause",
            "field_content": {
                "format": "delimited",
                "shape": "table",
                "row_separator": "\n|",
                "column_separator": "~",
                "columns": [
                    {"name": "position", "type": "number"},
                    {"name": "clause", "type": "text"},
                ],
            },
        }

    def test_numeric_positions_define_canonical_order_not_lexical_order(self):
        result = self.run_runtime({
            "raw": "| 10 ~ SELECT\n| 2 ~ WHERE\n| 1 ~ FROM",
            "config": self.config(),
        })
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(result["canonicalIds"], ["row-3", "row-2", "row-1"])
        self.assertEqual(
            [item["display"] for item in result["items"]],
            ["SELECT", "WHERE", "FROM"],
        )

    def test_duplicate_numeric_positions_are_rejected_after_number_normalization(self):
        result = self.run_runtime({
            "raw": "| 01 ~ First\n| 1 ~ Second",
            "config": self.config(),
        })
        self.assertFalse(result["valid"])
        self.assertEqual(
            [error["code"] for error in result["errors"]],
            ["SEQUENCE_POSITION_DUPLICATE"],
        )

    def test_duplicate_display_labels_are_allowed_because_rows_have_distinct_ids(self):
        result = self.run_runtime({
            "raw": "| 1 ~ SELECT\n| 2 ~ SELECT",
            "config": self.config(),
        })
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual([item["id"] for item in result["items"]], ["row-1", "row-2"])
        self.assertEqual([item["display"] for item in result["items"]], ["SELECT", "SELECT"])

    def test_invalid_rows_and_non_finite_positions_are_reported(self):
        result = self.run_runtime({
            "raw": "| NaN ~ SELECT\n| only-one-cell",
            "config": self.config(),
        })
        self.assertFalse(result["valid"])
        self.assertEqual(
            {error["code"] for error in result["errors"]},
            {"SEQUENCE_POSITION_INVALID", "SEQUENCE_ROW_INVALID"},
        )

    def test_empty_position_or_display_value_is_rejected(self):
        result = self.run_runtime({
            "raw": "| 1 ~ FROM\n|  ~ WHERE\n| 3 ~ ",
            "config": self.config(),
        })
        self.assertFalse(result["valid"])
        self.assertEqual(
            [error["code"] for error in result["errors"]],
            ["SEQUENCE_ROW_EMPTY", "SEQUENCE_ROW_EMPTY"],
        )

    def test_escaped_column_separator_remains_inside_display_value(self):
        result = self.run_runtime({
            "raw": "| 1 ~ SELECT\\~DISTINCT",
            "config": self.config(),
        })
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(result["items"][0]["display"], "SELECT~DISTINCT")

    def test_invalid_column_mapping_is_rejected(self):
        config = self.config()
        config["position_column"] = "clause"
        result = self.run_runtime({"raw": "| 1 ~ FROM", "config": config})
        self.assertFalse(result["valid"])
        self.assertEqual(result["errors"][0]["code"], "SEQUENCE_CONFIG_INVALID")

    def test_shuffle_is_a_copy_and_can_be_deterministically_verified(self):
        result = self.run_runtime({
            "action": "shuffle",
            "ids": ["a", "b", "c"],
            "random_values": [0],
        })
        self.assertEqual(result, ["b", "c", "a"])


if __name__ == "__main__":
    unittest.main()
