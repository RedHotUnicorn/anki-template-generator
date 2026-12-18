"""Node-backed tests for the isolated Activity data parser."""

import json
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "activity.js"


@unittest.skipUnless(shutil.which("node"), "Node.js is required for Activity runtime tests")
class ActivityParserTests(unittest.TestCase):
    def parse(self, payload):
        script = r"""
const fs = require("fs");
global.window = {};
eval(fs.readFileSync(process.argv[1], "utf8"));
const input = JSON.parse(fs.readFileSync(0, "utf8"));
process.stdout.write(JSON.stringify(window.AnkiTemplateActivity.parse(input)));
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(RUNTIME)],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout)

    def test_simple_facts_use_values_as_ids_and_display_text(self):
        result = self.parse({
            "facts": "| true ~ first\n| false ~ second",
            "factsField": "ActivityFacts",
        })
        self.assertTrue(result["valid"])
        self.assertEqual(
            result["relations"],
            [
                {"sourceId": "true", "targetId": "first"},
                {"sourceId": "false", "targetId": "second"},
            ],
        )
        self.assertEqual(result["sources"], [
            {"id": "true", "display": "true"},
            {"id": "false", "display": "false"},
        ])
        self.assertEqual(result["targets"], [
            {"id": "first", "display": "first"},
            {"id": "second", "display": "second"},
        ])

    def test_dimensions_and_independent_distractor_pools_resolve_ids(self):
        result = self.parse({
            "facts": "| berlin ~ de\n| paris ~ fr",
            "factsField": "Facts",
            "sourceDimensionField": "Cities",
            "sourceDimension": "| berlin ~ Berlin\n| paris ~ Paris\n| lisbon ~ Lisbon",
            "targetDimensionField": "Countries",
            "targetDimension": "| de ~ Germany\n| fr ~ France\n| pt ~ Portugal",
            "sourceDistractorsField": "CityDistractors",
            "sourceDistractors": "| lisbon",
            "targetDistractorsField": "CountryDistractors",
            "targetDistractors": "| pt",
        })
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(result["sources"], [
            {"id": "berlin", "display": "Berlin"},
            {"id": "paris", "display": "Paris"},
            {"id": "lisbon", "display": "Lisbon"},
        ])
        self.assertEqual(result["targets"], [
            {"id": "de", "display": "Germany"},
            {"id": "fr", "display": "France"},
            {"id": "pt", "display": "Portugal"},
        ])
        self.assertEqual(result["sourceDistractors"], [
            {"id": "lisbon", "display": "Lisbon"}
        ])
        self.assertEqual(result["targetDistractors"], [
            {"id": "pt", "display": "Portugal"}
        ])

    def test_exact_duplicates_and_blank_lines_are_ignored(self):
        result = self.parse({
            "facts": "\n| a ~ x\n\n| a ~ x\n| b ~ y\n",
            "factsField": "Facts",
        })
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(len(result["relations"]), 2)

    def test_conflicting_dimension_values_and_unresolved_ids_are_errors(self):
        result = self.parse({
            "facts": "| a ~ x",
            "factsField": "Facts",
            "sourceDimensionField": "Sources",
            "sourceDimension": "| a ~ Alpha\n| a ~ Another Alpha",
            "targetDimensionField": "Targets",
            "targetDimension": "| other ~ Other",
        })
        self.assertFalse(result["valid"])
        self.assertEqual(
            {error["code"] for error in result["errors"]},
            {"DIMENSION_ID_CONFLICT", "TARGET_ID_UNRESOLVED"},
        )

    def test_malformed_fact_and_empty_required_input_are_reported(self):
        result = self.parse({
            "facts": "| a ~ ",
            "factsField": "Facts",
        })
        self.assertFalse(result["valid"])
        self.assertIn("FACT_ROW_INVALID", {error["code"] for error in result["errors"]})


if __name__ == "__main__":
    unittest.main()
