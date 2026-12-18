"""Node-backed tests for the isolated Activity data parser."""

import json
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
TOKENIZER = (\n    ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "table_tokenizer.js"\n)

RUNTIME = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "activity.js"


@unittest.skipUnless(shutil.which("node"), "Node.js is required for Activity runtime tests")
class ActivityParserTests(unittest.TestCase):
    def parse(self, payload):
        script = r"""
const fs = require("fs");
global.window = {};
eval(fs.readFileSync(process.argv[1], "utf8"));
eval(fs.readFileSync(process.argv[2], "utf8"));
const input = JSON.parse(fs.readFileSync(0, "utf8"));
process.stdout.write(JSON.stringify(window.AnkiTemplateActivity.parse(input)));
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(TOKENIZER), str(RUNTIME)],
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
eval(fs.readFileSync(process.argv[2], "utf8"));
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const parsed = window.AnkiTemplateActivity.parse(input.data);
process.stdout.write(JSON.stringify(
  window.AnkiTemplateActivity.buildDirectionModel(parsed, input.direction)
));
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(TOKENIZER), str(RUNTIME)],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout)


    def select(self, payload):
        script = r"""
const fs = require("fs");
global.window = {};
eval(fs.readFileSync(process.argv[1], "utf8"));
eval(fs.readFileSync(process.argv[2], "utf8"));
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const parsed = window.AnkiTemplateActivity.parse(input.data);
const model = window.AnkiTemplateActivity.buildDirectionModel(parsed, input.direction);
const values = input.random_values || [0.25];
let index = 0;
const random = () => values[index++ % values.length];
process.stdout.write(JSON.stringify(
  window.AnkiTemplateActivity.select(model, input.selection, random)
));
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(TOKENIZER), str(RUNTIME)],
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

    def test_dimensions_support_optional_rich_html_and_literal_column_separators(self):
        result = self.parse({
            "facts": "| berlin ~ de\n| munich ~ de\n| london ~ de",
            "factsField": "Facts",
            "sourceDimensionField": "Cities",
            "sourceDimension": (
                '| berlin ~ Berlin\n'
                '| munich ~ Munich ~ <img src="munich.png" alt="Munich ~ Bavaria">\n'
                '| london ~ London ~ '
            ),
        })
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(result["sources"], [
            {"id": "berlin", "display": "Berlin"},
            {
                "id": "munich",
                "display": "Munich",
                "rich": '<img src="munich.png" alt="Munich ~ Bavaria">',
            },
            {"id": "london", "display": "London"},
        ])

    def test_direction_model_preserves_rich_content_in_both_directions(self):
        data = {
            "facts": "| berlin ~ germany",
            "factsField": "Facts",
            "sourceDimensionField": "Cities",
            "sourceDimension": '| berlin ~ Berlin ~ <img src="berlin.png">',
            "targetDimensionField": "Countries",
            "targetDimension": '| germany ~ Germany ~ <strong>Germany</strong>',
        }
        forward = self.build({
            "direction": "source_to_target",
            "data": data,
        })
        reverse = self.build({
            "direction": "target_to_source",
            "data": data,
        })
        self.assertTrue(forward["valid"], forward["errors"])
        self.assertTrue(reverse["valid"], reverse["errors"])
        self.assertEqual(forward["items"][0]["rich"], '<img src="berlin.png">')
        self.assertEqual(forward["groups"][0]["rich"], '<strong>Germany</strong>')
        self.assertEqual(reverse["items"][0]["rich"], '<strong>Germany</strong>')
        self.assertEqual(reverse["groups"][0]["rich"], '<img src="berlin.png">')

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
                "facts": "| berlin ~ de\n| munich ~ de\n| paris ~ fr",
                "factsField": "Facts",
                "sourceDimensionField": "Cities",
                "sourceDimension": "| berlin ~ Berlin\n| munich ~ Munich\n| paris ~ Paris\n| hamburg ~ Hamburg",
                "targetDimensionField": "Countries",
                "targetDimension": "| de ~ Germany\n| fr ~ France\n| es ~ Spain",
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
                "facts": "| berlin ~ de\n| munich ~ de\n| paris ~ fr",
                "factsField": "Facts",
                "sourceDimensionField": "Cities",
                "sourceDimension": "| berlin ~ Berlin\n| munich ~ Munich\n| paris ~ Paris\n| hamburg ~ Hamburg",
                "targetDimensionField": "Countries",
                "targetDimension": "| de ~ Germany\n| fr ~ France\n| es ~ Spain",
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
                "facts": "| a ~ x\n| b ~ y",
                "factsField": "Facts",
                "targetDistractorsField": "MoreTargets",
                "targetDistractors": "| x\n| z"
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


    def test_selection_all_keeps_every_item_and_only_relevant_groups_plus_distractors(self):
        result = self.select({
            "direction": "source_to_target",
            "selection": {"mode": "all"},
            "data": {
                "facts": "| a ~ x\n| b ~ y",
                "factsField": "Facts",
                "targetDistractorsField": "Extra",
                "targetDistractors": "| z"
            }
        })
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(result["selectedIds"], ["a", "b"])
        self.assertEqual([group["id"] for group in result["groups"]], ["x", "y", "z"])
        self.assertEqual(result["groupCounts"], {"x": 1, "y": 1})

    def test_random_selection_uses_count_and_preserves_input_order_without_shuffle(self):
        result = self.select({
            "direction": "source_to_target",
            "selection": {"mode": "random", "count": 3},
            "random_values": [0.1, 0.8, 0.3, 0.6],
            "data": {
                "facts": "| a ~ x\n| b ~ x\n| c ~ y\n| d ~ y\n| e ~ z",
                "factsField": "Facts"
            }
        })
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(result["count"], 3)
        self.assertEqual(result["direction"], "source_to_target")
        self.assertEqual(result["itemSide"], "source")
        self.assertEqual(result["groupSide"], "target")
        order = ["a", "b", "c", "d", "e"]
        indexes = [order.index(item_id) for item_id in result["selectedIds"]]
        self.assertEqual(indexes, sorted(indexes))

    def test_balanced_selection_distributes_items_across_groups(self):
        result = self.select({
            "direction": "source_to_target",
            "selection": {"mode": "balanced", "count": 6},
            "random_values": [0.5],
            "data": {
                "facts": (
                    "| a ~ A\n| b ~ A\n| c ~ A\n"
                    "| d ~ B\n| e ~ B\n| f ~ B\n"
                    "| g ~ C\n| h ~ C\n| i ~ C"
                ),
                "factsField": "Facts"
            }
        })
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(result["count"], 6)
        self.assertEqual(set(result["groupCounts"].values()), {2})

    def test_random_selection_honors_min_per_group_with_many_to_many_links(self):
        result = self.select({
            "direction": "source_to_target",
            "selection": {"mode": "random", "count": 3, "min_per_group": 1},
            "random_values": [0.4, 0.6, 0.2],
            "data": {
                "facts": "| a ~ A\n| b ~ A\n| b ~ B\n| c ~ B\n| d ~ C",
                "factsField": "Facts"
            }
        })
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(result["count"], 3)
        self.assertTrue(all(value >= 1 for value in result["groupCounts"].values()))

    def test_balanced_selection_can_satisfy_min_per_group(self):
        result = self.select({
            "direction": "source_to_target",
            "selection": {"mode": "balanced", "count": 3, "min_per_group": 1},
            "random_values": [0.25],
            "data": {
                "facts": "| a ~ A\n| b ~ B\n| c ~ C\n| d ~ A",
                "factsField": "Facts"
            }
        })
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(set(result["groupCounts"].values()), {1})

    def test_selection_reports_impossible_min_per_group_constraints(self):
        too_small = self.select({
            "direction": "source_to_target",
            "selection": {"mode": "random", "count": 2, "min_per_group": 1},
            "data": {
                "facts": "| a ~ A\n| b ~ B\n| c ~ C",
                "factsField": "Facts"
            }
        })
        unavailable = self.select({
            "direction": "source_to_target",
            "selection": {"mode": "all", "min_per_group": 2},
            "data": {
                "facts": "| a ~ A\n| b ~ B\n| c ~ B",
                "factsField": "Facts"
            }
        })
        self.assertFalse(too_small["valid"])
        self.assertEqual(too_small["errors"][0]["code"], "SELECTION_MIN_PER_GROUP_COUNT")
        self.assertFalse(unavailable["valid"])
        self.assertEqual(
            unavailable["errors"][0]["code"],
            "SELECTION_MIN_PER_GROUP_UNAVAILABLE",
        )

    def test_item_and_group_shuffle_are_independent(self):
        result = self.select({
            "direction": "source_to_target",
            "selection": {
                "mode": "all",
                "shuffle_items": True,
                "shuffle_groups": False
            },
            "random_values": [0.0],
            "data": {
                "facts": "| a ~ X\n| b ~ Y\n| c ~ Z",
                "factsField": "Facts"
            }
        })
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(result["selectedIds"], ["b", "c", "a"])
        self.assertEqual([group["id"] for group in result["groups"]], ["X", "Y", "Z"])


    def test_group_shuffle_does_not_change_item_order(self):
        result = self.select({
            "direction": "source_to_target",
            "selection": {
                "mode": "all",
                "shuffle_items": False,
                "shuffle_groups": True
            },
            "random_values": [0.0],
            "data": {
                "facts": "| a ~ X\n| b ~ Y\n| c ~ Z",
                "factsField": "Facts"
            }
        })
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(result["selectedIds"], ["a", "b", "c"])
        self.assertEqual(
            [group["id"] for group in result["groups"]],
            ["Y", "Z", "X"],
        )

    def test_selection_validates_mode_count_and_shuffle_options(self):
        invalid_mode = self.select({
            "direction": "source_to_target",
            "selection": {"mode": "weighted"},
            "data": {"facts": "| a ~ A", "factsField": "Facts"}
        })
        missing_count = self.select({
            "direction": "source_to_target",
            "selection": {"mode": "random"},
            "data": {"facts": "| a ~ A", "factsField": "Facts"}
        })
        excess_count = self.select({
            "direction": "source_to_target",
            "selection": {"mode": "random", "count": 2},
            "data": {"facts": "| a ~ A", "factsField": "Facts"}
        })
        invalid_shuffle = self.select({
            "direction": "source_to_target",
            "selection": {"mode": "all", "shuffle_items": "yes"},
            "data": {"facts": "| a ~ A", "factsField": "Facts"}
        })
        self.assertEqual(invalid_mode["errors"][0]["code"], "SELECTION_MODE_INVALID")
        self.assertEqual(missing_count["errors"][0]["code"], "SELECTION_COUNT_INVALID")
        self.assertEqual(excess_count["errors"][0]["code"], "SELECTION_COUNT_EXCEEDS_ITEMS")
        self.assertEqual(invalid_shuffle["errors"][0]["code"], "SELECTION_SHUFFLE_INVALID")

    def test_malformed_fact_and_empty_required_input_are_reported(self):
        result = self.parse({
            "facts": "| a ~ ",
            "factsField": "Facts",
        })
        self.assertFalse(result["valid"])
        self.assertIn("FACT_ROW_INVALID", {error["code"] for error in result["errors"]})


if __name__ == "__main__":
    unittest.main()
