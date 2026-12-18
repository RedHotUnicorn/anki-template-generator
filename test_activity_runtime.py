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

    def build(self, payload):
        script = r"""
const fs = require("fs");
global.window = {};
eval(fs.readFileSync(process.argv[1], "utf8"));
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const parsed = window.AnkiTemplateActivity.parse(input.data);
process.stdout.write(JSON.stringify(
  window.AnkiTemplateActivity.buildDirectionModel(parsed, input.direction)
));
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
        ])
        self.assertEqual(result["targets"], [
            {"id": "de", "display": "Germany"},
            {"id": "fr", "display": "France"},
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


    def test_source_to_target_builds_items_groups_and_target_distractors(self):
        result = self.build({
            "direction": "source_to_target",
            "data": {
                "facts": "| berlin ~ de\\n| munich ~ de\\n| paris ~ fr",
                "factsField": "Facts",
                "sourceDimensionField": "Cities",
                "sourceDimension": "| berlin ~ Berlin\\n| munich ~ Munich\\n| paris ~ Paris\\n| hamburg ~ Hamburg",
                "targetDimensionField": "Countries",
                "targetDimension": "| de ~ Germany\\n| fr ~ France\\n| es ~ Spain",
                "sourceDistractorsField": "CityDistractors",
                "sourceDistractors": "| hamburg",
                "targetDistractorsField": "CountryDistractors",
                "targetDistractors": "| es"
            }
        })
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(result["itemSide"], "source")
        self.assertEqual(result["groupSide"], "target")
        self.assertEqual(
            [(item["id"], item["display"], item["correctGroupIds"]) for item in result["items"]],
            [
                ("berlin", "Berlin", ["de"]),
                ("munich", "Munich", ["de"]),
                ("paris", "Paris", ["fr"]),
            ],
        )
        self.assertEqual(
            [(group["id"], group["display"], group["isDistractor"]) for group in result["groups"]],
            [
                ("de", "Germany", False),
                ("fr", "France", False),
                ("es", "Spain", True),
            ],
        )
        self.assertNotIn("hamburg", [item["id"] for item in result["items"]])

    def test_target_to_source_supports_multiple_correct_groups_and_source_distractors(self):
        result = self.build({
            "direction": "target_to_source",
            "data": {
                "facts": "| berlin ~ de\\n| munich ~ de\\n| paris ~ fr",
                "factsField": "Facts",
                "sourceDimensionField": "Cities",
                "sourceDimension": "| berlin ~ Berlin\\n| munich ~ Munich\\n| paris ~ Paris\\n| hamburg ~ Hamburg",
                "targetDimensionField": "Countries",
                "targetDimension": "| de ~ Germany\\n| fr ~ France\\n| es ~ Spain",
                "sourceDistractorsField": "CityDistractors",
                "sourceDistractors": "| hamburg",
                "targetDistractorsField": "CountryDistractors",
                "targetDistractors": "| es"
            }
        })
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(result["itemSide"], "target")
        self.assertEqual(result["groupSide"], "source")
        self.assertEqual(
            [(item["id"], item["display"], item["correctGroupIds"]) for item in result["items"]],
            [
                ("de", "Germany", ["berlin", "munich"]),
                ("fr", "France", ["paris"]),
            ],
        )
        self.assertEqual(
            [(group["id"], group["display"], group["isDistractor"]) for group in result["groups"]],
            [
                ("berlin", "Berlin", False),
                ("munich", "Munich", False),
                ("paris", "Paris", False),
                ("hamburg", "Hamburg", True),
            ],
        )
        self.assertNotIn("es", [item["id"] for item in result["items"]])

    def test_group_distractor_already_in_facts_is_not_duplicated_or_relabelled(self):
        result = self.build({
            "direction": "source_to_target",
            "data": {
                "facts": "| a ~ x\\n| b ~ y",
                "factsField": "Facts",
                "targetDistractorsField": "MoreTargets",
                "targetDistractors": "| x\\n| z"
            }
        })
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual([group["id"] for group in result["groups"]], ["x", "y", "z"])
        self.assertEqual(
            [group["isDistractor"] for group in result["groups"]],
            [False, False, True],
        )

    def test_direction_model_rejects_invalid_direction_or_unparsed_data(self):
        invalid_direction = self.build({
            "direction": "sideways",
            "data": {"facts": "| a ~ x", "factsField": "Facts"}
        })
        invalid_input = self.build({
            "direction": "source_to_target",
            "data": {"facts": "| a ~ ", "factsField": "Facts"}
        })
        self.assertFalse(invalid_direction["valid"])
        self.assertEqual(invalid_direction["errors"][0]["code"], "ACTIVITY_DIRECTION_INVALID")
        self.assertFalse(invalid_input["valid"])
        self.assertEqual(invalid_input["errors"][0]["code"], "ACTIVITY_DATA_INVALID")

    def test_malformed_fact_and_empty_required_input_are_reported(self):
        result = self.parse({
            "facts": "| a ~ ",
            "factsField": "Facts",
        })
        self.assertFalse(result["valid"])
        self.assertIn("FACT_ROW_INVALID", {error["code"] for error in result["errors"]})


if __name__ == "__main__":
    unittest.main()
