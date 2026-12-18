"""Node-backed tests for the shared Activity and Sequence table tokenizer."""

import json
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
RUNTIME = (
    ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "table_tokenizer.js"
)


@unittest.skipUnless(shutil.which("node"), "Node.js is required for table tokenizer tests")
class TableTokenizerTests(unittest.TestCase):
    def split(self, raw, row_separator="\n|", column_separator="~", max_column_splits=None):
        script = r"""
const fs = require("fs");
global.window = {};
eval(fs.readFileSync(process.argv[1], "utf8"));
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const maxSplits = Object.prototype.hasOwnProperty.call(input, "maxColumnSplits")
  ? input.maxColumnSplits : undefined;
process.stdout.write(JSON.stringify(window.AnkiTemplateTableTokenizer.split(
  input.raw, input.rowSeparator, input.columnSeparator, maxSplits
)));
"""
        payload = {
            "raw": raw,
            "rowSeparator": row_separator,
            "columnSeparator": column_separator,
        }
        if max_column_splits is not None:
            payload["maxColumnSplits"] = max_column_splits
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(RUNTIME)],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout)

    def test_normalizes_line_endings_collapses_blank_lines_and_skips_empty_rows(self):
        result = self.split(
            "\n| alpha ~ first\r\n\r\n|   \r\n| beta ~ second\r"
        )
        self.assertEqual(result, [["alpha", "first"], ["beta", "second"]])

    def test_escaped_column_and_row_separators_and_backslashes_remain_literal(self):
        result = self.split(
            "\n|| first\\::literal:: second\\\n||row:: tail\\\\path\n|| next:: end",
            row_separator="\n||",
            column_separator="::",
            max_column_splits=1,
        )
        self.assertEqual(
            result,
            [
                ["first::literal", "second\n||row:: tail\\path"],
                ["next", "end"],
            ],
        )

    def test_maximum_column_splits_preserves_remaining_delimiters_in_last_cell(self):
        raw = "| id ~ short ~ rich ~ more"
        self.assertEqual(
            self.split(raw, max_column_splits=2),
            [["id", "short", "rich ~ more"]],
        )
        self.assertEqual(
            self.split(raw, max_column_splits=1),
            [["id", "short ~ rich ~ more"]],
        )

    def test_missing_column_split_limit_allows_all_columns(self):
        self.assertEqual(
            self.split("| first ~ second ~ third"),
            [["first", "second", "third"]],
        )


if __name__ == "__main__":
    unittest.main()
