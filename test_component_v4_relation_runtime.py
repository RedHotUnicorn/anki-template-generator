"""Node-backed tests for Component Mode v4 Relation parsing and attempts."""

import json
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "relation_v4.js"
CONTENT = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "content_v4.js"
TOKENIZER = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "table_tokenizer.js"
PERSISTENCE = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "attempt_persistence.js"


@unittest.skipUnless(shutil.which("node"), "Node.js is required for v4 Relation runtime tests")
class V4RelationRuntimeTests(unittest.TestCase):
    def run_runtime(self, payload):
        script = r"""
const fs = require("fs");
const input = JSON.parse(fs.readFileSync(0, "utf8"));
global.window = {};
const registeredActions = Object.create(null);
window.AnkiTemplate = {
  registerGlobalAction: (name, handler) => {
    registeredActions[name] = handler;
    return true;
  },
  reportDiagnostic: () => {}
};
eval(fs.readFileSync(process.argv[1], "utf8"));
eval(fs.readFileSync(process.argv[2], "utf8"));
eval(fs.readFileSync(process.argv[3], "utf8"));
eval(fs.readFileSync(process.argv[4], "utf8"));
const api = window.AnkiTemplateV4Relation;
const parsed = api.parseData(input.config, input.fields);
if (input.action === "actions") {
  process.stdout.write(JSON.stringify(Object.keys(registeredActions).sort()));
} else if (input.action === "parse") {
  process.stdout.write(JSON.stringify(parsed));
} else if (input.action === "build") {
  const model = api.buildModel(parsed, input.config.direction);
  process.stdout.write(JSON.stringify({ parsed, model }));
} else if (input.action === "attempt") {
  const model = api.buildModel(parsed, input.config.direction);
  const created = api.create(model, {
    taskId: input.config.id,
    attemptId: "attempt-fixed",
    contextSignature: "context-fixed"
  });
  let state = created.state;
  const changes = [];
  input.toggles.forEach(toggle => {
    const changed = api.togglePair(state, toggle.item, toggle.group);
    changes.push({ valid: changed.valid, errors: changed.errors });
    if (changed.valid) state = changed.state;
  });
  const result = api.evaluate(state, parsed.expectedPairs);
  process.stdout.write(JSON.stringify({ created, state, changes, result }));
} else if (input.action === "lifecycle") {
  const model = api.buildModel(parsed, input.config.direction);
  const storageData = Object.create(null);
  const storage = {
    setItem: (key, value) => { storageData[key] = value; },
    getItem: key => Object.prototype.hasOwnProperty.call(storageData, key) ? storageData[key] : null,
    removeItem: key => { delete storageData[key]; }
  };
  const identity = { taskId: input.config.id, scope: "scope-a" };
  const context = { config: input.config, fields: input.fields };
  const started = api.begin(model, identity, context, storage, {
    now: 1000,
    random: () => 0.5
  });
  const changed = api.togglePair(started.state, "c1", "t1");
  const saved = api.save(started.key, changed.state, storage);
  const restored = api.restore(identity, context, storage);
  const different = api.restore(
    identity,
    { config: input.config, fields: Object.assign({}, input.fields, { source_pool: "|changed~Changed" }) },
    storage
  );
  process.stdout.write(JSON.stringify({
    started: { ok: started.ok, persisted: started.persisted, key: started.key },
    saved,
    restored: { ok: restored.ok, pairs: restored.state && restored.state.pairs },
    different: { ok: different.ok, reason: different.reason }
  }));
} else if (input.action === "controller") {
  const model = api.buildModel(parsed, input.config.direction);
  const created = api.create(model, {
    taskId: input.config.id,
    attemptId: "attempt-controller",
    contextSignature: "context-controller"
  });
  const storage = {
    setItem: () => {},
    getItem: () => null,
    removeItem: () => {}
  };
  const controller = api.createController(created.state, "key", storage);
  controller.toggleGroup("t1");
  const selected = controller.getSelectedGroupIds();
  controller.toggleGroup("t1");
  const cleared = controller.getSelectedGroupIds();
  const moved = controller.moveGroup(1);
  const focusIndex = controller.getGroupIndex();
  const focusedToggle = controller.toggleFocusedGroup();
  const focusedSelection = controller.getSelectedGroupIds();
  const movedToEnd = controller.moveGroup(1);
  const cannotMovePastEnd = controller.moveGroup(1);
  process.stdout.write(JSON.stringify({
    valid: controller.valid,
    itemCount: controller.getState().items.length,
    groupCount: controller.getState().groups.length,
    selected,
    cleared,
    moved,
    focusIndex,
    focusedToggle,
    focusedSelection,
    movedToEnd,
    cannotMovePastEnd
  }));
} else if (input.action === "result_controller") {
  function panel() {
    return {
      className: "atg-v4-relation__result",
      attributes: {},
      setAttribute: function (name, value) { this.attributes[name] = value; },
      scrollIntoView: function () {}
    };
  }
  const panels = [panel(), panel(), panel()];
  const controller = api.createResultController(panels);
  const initial = controller.getFocusIndex();
  const moved = controller.moveResult(1);
  const afterMove = controller.getFocusIndex();
  const movedBack = controller.moveResult(-1);
  const cannotMoveBefore = controller.moveResult(-1);
  process.stdout.write(JSON.stringify({
    initial,
    moved,
    afterMove,
    movedBack,
    cannotMoveBefore,
    current: panels.map(p => p.attributes["aria-current"] || "false"),
    classes: panels.map(p => p.className)
  }));
} else if (input.action === "controller_storage_failure") {
  const model = api.buildModel(parsed, input.config.direction);
  const created = api.create(model, {
    taskId: input.config.id,
    attemptId: "attempt-no-storage",
    contextSignature: "context-no-storage"
  });
  const storage = {
    setItem: () => { throw new Error("quota exceeded"); },
    getItem: () => null,
    removeItem: () => {}
  };
  const controller = api.createController(created.state, "key", storage);
  const changed = controller.toggleGroup("t1");
  process.stdout.write(JSON.stringify({
    changed,
    selected: controller.getSelectedGroupIds()
  }));
} else {
  throw new Error("Unknown test action");
}
"""
        result = subprocess.run(
            [
                shutil.which("node"),
                "-e",
                script,
                str(TOKENIZER),
                str(PERSISTENCE),
                str(CONTENT),
                str(RUNTIME),
            ],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout)

    def setUp(self):
        self.config = {
            "id": "city-categories",
            "direction": "source_to_target",
            "source_pool": {
                "field": "Cities",
                "columns": [
                    {"name": "id", "type": "text"},
                    {"name": "short", "type": "text"},
                    {"name": "rich", "type": "text"},
                ],
                "row_separator": "\n|",
                "column_separator": "~",
            },
            "target_pool": {
                "field": "Categories",
                "columns": [
                    {"name": "id", "type": "text"},
                    {"name": "short", "type": "text"},
                    {"name": "rich", "type": "text"},
                ],
                "row_separator": "\n|",
                "column_separator": "~",
            },
            "expected_relations": {
                "field": "CityCategories",
                "columns": [
                    {"name": "source_id", "type": "text"},
                    {"name": "target_id", "type": "text"},
                ],
                "row_separator": "\n|",
                "column_separator": "~",
            },
            "distractors": {
                "target": {
                    "field": "CategoryDistractors",
                    "columns": [{"name": "id", "type": "text"}],
                    "row_separator": "\n|",
                    "column_separator": "~",
                }
            },
        }
        self.fields = {
            "source_pool": (
                "|c1~Madrid~<strong>Madrid</strong>\n"
                "|c2~Paris~"
            ),
            "target_pool": (
                "|t1~Europe~<em>Europe</em>\n"
                "|t2~Capital~\n"
                "|t3~Asia~"
            ),
            "expected_relations": (
                "|c1~t1\n"
                "|c2~t1\n"
                "|c2~t2"
            ),
            "distractors_target": "|t3",
        }

    def run_action(self, action, **extra):
        return self.run_runtime({
            "action": action,
            "config": self.config,
            "fields": self.fields,
            **extra,
        })

    def test_build_uses_expected_relation_order_and_adds_target_distractors(self):
        result = self.run_action("build")
        model = result["model"]
        self.assertTrue(model["valid"], model["errors"])
        self.assertEqual([item["id"] for item in model["items"]], ["c1", "c2"])
        self.assertEqual([group["id"] for group in model["groups"]], ["t1", "t2", "t3"])
        self.assertEqual(model["items"][0]["rich"], "<strong>Madrid</strong>")
        self.assertEqual(model["groups"][0]["rich"], "<em>Europe</em>")
        self.assertFalse(model["groups"][0]["isDistractor"])
        self.assertTrue(model["groups"][2]["isDistractor"])

    def test_single_source_select_is_the_same_relation_model(self):
        self.fields["source_pool"] = "|c1~Madrid~"
        self.fields["expected_relations"] = "|c1~t1\n|c1~t2"
        result = self.run_action("build")
        model = result["model"]
        self.assertTrue(model["valid"], model["errors"])
        self.assertEqual([item["id"] for item in model["items"]], ["c1"])
        self.assertEqual([group["id"] for group in model["groups"]], ["t1", "t2", "t3"])

    def test_reverse_direction_uses_target_as_prompt_and_source_as_options(self):
        self.config["direction"] = "target_to_source"
        self.config["distractors"] = {
            "source": {
                "field": "CityDistractors",
                "columns": [{"name": "id", "type": "text"}],
                "row_separator": "\n|",
                "column_separator": "~",
            }
        }
        self.fields["distractors_source"] = "|c3"
        self.fields["source_pool"] += "\n|c3~Rome~"
        result = self.run_action("build")
        model = result["model"]
        self.assertEqual(model["itemSide"], "target")
        self.assertEqual(model["groupSide"], "source")
        self.assertEqual([item["id"] for item in model["items"]], ["t1", "t2"])
        self.assertEqual([group["id"] for group in model["groups"]], ["c1", "c2", "c3"])
        self.assertTrue(model["groups"][2]["isDistractor"])

    def test_parser_rejects_duplicate_pool_ids_and_unresolved_or_duplicate_pairs(self):
        duplicate_ids = dict(self.fields)
        duplicate_ids["source_pool"] += "\n|c1~Duplicate~"
        self.assertFalse(self.run_runtime({
            "action": "parse",
            "config": self.config,
            "fields": duplicate_ids,
        })["valid"])

        unresolved = dict(self.fields)
        unresolved["expected_relations"] += "\n|missing~t1"
        self.assertFalse(self.run_runtime({
            "action": "parse",
            "config": self.config,
            "fields": unresolved,
        })["valid"])

        duplicate_pairs = dict(self.fields)
        duplicate_pairs["expected_relations"] += "\n|c1~t1"
        self.assertFalse(self.run_runtime({
            "action": "parse",
            "config": self.config,
            "fields": duplicate_pairs,
        })["valid"])

    def test_parser_rejects_distractor_ids_outside_their_pool(self):
        fields = dict(self.fields)
        fields["distractors_target"] = "|not-in-categories"
        result = self.run_runtime({
            "action": "parse",
            "config": self.config,
            "fields": fields,
        })
        self.assertFalse(result["valid"])
        self.assertIn("cannot be resolved", result["errors"][0]["message"])

    def test_pair_toggle_stores_canonical_source_target_pairs_and_can_undo(self):
        result = self.run_action(
            "attempt",
            toggles=[
                {"item": "c1", "group": "t1"},
                {"item": "c1", "group": "t1"},
            ],
        )
        self.assertTrue(result["created"]["valid"])
        self.assertEqual(result["changes"], [
            {"valid": True, "errors": []},
            {"valid": True, "errors": []},
        ])
        self.assertEqual(result["state"]["pairs"], [])

    def test_evaluation_distinguishes_matched_missing_and_extra_pairs(self):
        result = self.run_action(
            "attempt",
            toggles=[
                {"item": "c1", "group": "t1"},
                {"item": "c2", "group": "t1"},
                {"item": "c2", "group": "t3"},
            ],
        )
        evaluation = result["result"]
        self.assertTrue(evaluation["valid"])
        self.assertFalse(evaluation["allCorrect"])
        self.assertEqual(evaluation["summary"]["matchedCorrectLinks"], 2)
        self.assertEqual(evaluation["summary"]["missingCorrectLinks"], 1)
        self.assertEqual(evaluation["summary"]["incorrectLinks"], 1)
        self.assertEqual(
            [item["status"] for item in evaluation["items"]],
            ["correct", "incorrect"],
        )

    def test_reverse_attempt_keeps_pairs_in_canonical_source_target_order(self):
        self.config["direction"] = "target_to_source"
        result = self.run_action(
            "attempt",
            toggles=[{"item": "t1", "group": "c1"}],
        )
        self.assertEqual(result["state"]["pairs"], [["c1", "t1"]])
        self.assertEqual(result["result"]["summary"]["matchedCorrectLinks"], 1)

    def test_storage_restores_exact_attempt_and_rejects_changed_field_context(self):
        result = self.run_action("lifecycle")
        self.assertTrue(result["started"]["ok"])
        self.assertTrue(result["saved"]["ok"])
        self.assertTrue(result["restored"]["ok"])
        self.assertEqual(result["restored"]["pairs"], [["c1", "t1"]])
        self.assertFalse(result["different"]["ok"])
        self.assertEqual(result["different"]["reason"], "missing")



    def test_failed_attempt_write_does_not_update_visible_relation_selection(self):
        result = self.run_action("controller_storage_failure")
        self.assertFalse(result["changed"])
        self.assertEqual(result["selected"], [])

    def test_relation_registers_semantic_keyboard_and_user_action_names(self):
        actions = self.run_action("actions")
        self.assertEqual(actions, [
            "relation.answer_toggle",
            "relation.option_next",
            "relation.option_previous",
            "relation.overview_toggle",
            "relation.question_next",
            "relation.question_previous",
        ])

    def test_front_option_focus_moves_with_bounds_and_toggles_focused_option(self):
        result = self.run_action("controller")
        self.assertEqual(result["focusIndex"], 1)
        self.assertTrue(result["moved"])
        self.assertTrue(result["focusedToggle"])
        self.assertEqual(result["focusedSelection"], ["t2"])
        self.assertTrue(result["movedToEnd"])
        self.assertFalse(result["cannotMovePastEnd"])

    def test_back_result_focus_moves_between_result_cards_without_wrapping(self):
        result = self.run_action("result_controller")
        self.assertEqual(result["initial"], 0)
        self.assertTrue(result["moved"])
        self.assertEqual(result["afterMove"], 1)
        self.assertTrue(result["movedBack"])
        self.assertFalse(result["cannotMoveBefore"])
        self.assertEqual(result["current"], ["true", "false", "false"])
        self.assertIn("is-focused", result["classes"][0])
        self.assertNotIn("is-focused", result["classes"][1])

    def test_front_controller_toggles_a_single_source_option(self):
        self.fields["source_pool"] = "|c1~Madrid~"
        self.fields["expected_relations"] = "|c1~t1"
        result = self.run_action("controller")
        self.assertTrue(result["valid"])
        self.assertEqual(result["itemCount"], 1)
        self.assertEqual(result["selected"], ["t1"])
        self.assertEqual(result["cleared"], [])


if __name__ == "__main__":
    unittest.main()
