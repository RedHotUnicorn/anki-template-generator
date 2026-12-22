"""Node-backed tests for Component Mode v4 Reorder data and attempts."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXAMPLE = ROOT / "examples" / "v4" / "04-reorder"
TOKENIZER = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "table_tokenizer.js"
PERSISTENCE = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "attempt_persistence.js"
CONTENT = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "content_v4.js"
RUNTIME = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "reorder_v4.js"


@unittest.skipUnless(shutil.which("node"), "Node.js is required for v4 Reorder runtime tests")
class V4ReorderRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = json.loads((EXAMPLE / "template.json").read_text(encoding="utf-8"))
        cls.fields = json.loads((EXAMPLE / "note-fields.json").read_text(encoding="utf-8"))
        cls.task = dict(cls.config["front"][0])
        field_name = cls.task["items"]["field"]
        descriptor = cls.config["field_content"][field_name]
        cls.task["items"] = dict(descriptor, field=field_name)

    def run_runtime(self, action, raw=None):
        script = r"""
const fs = require("fs");
const input = JSON.parse(fs.readFileSync(0, "utf8"));
global.window = {};
const registeredActions = Object.create(null);
window.AnkiTemplate = {
  registerGlobalAction: (name, handler) => { registeredActions[name] = handler; return true; },
  reportDiagnostic: () => {}
};
eval(fs.readFileSync(process.argv[1], "utf8"));
eval(fs.readFileSync(process.argv[2], "utf8"));
eval(fs.readFileSync(process.argv[3], "utf8"));
eval(fs.readFileSync(process.argv[4], "utf8"));
const api = window.AnkiTemplateV4Reorder;
const parsed = api.parseData(input.task, input.raw);
if (input.action === "actions") {
  process.stdout.write(JSON.stringify(Object.keys(registeredActions).sort()));
} else if (input.action === "parse") {
  process.stdout.write(JSON.stringify(parsed));
} else if (input.action === "attempt") {
  const created = api.createAttempt(parsed, {
    taskId: input.task.id, attemptId: "attempt-fixed", contextSignature: "context-fixed"
  }, () => 0.5);
  process.stdout.write(JSON.stringify({
    parsed, created, evaluation: api.evaluate(created.state)
  }));
} else if (input.action === "controller") {
  const created = api.createAttempt(parsed, {
    taskId: input.task.id, attemptId: "attempt-controller", contextSignature: "context-controller"
  }, () => 0);
  const store = Object.create(null);
  const storage = {
    setItem: (key, value) => { store[key] = value; },
    getItem: key => Object.prototype.hasOwnProperty.call(store, key) ? store[key] : null,
    removeItem: key => { delete store[key]; }
  };
  const key = "test-key";
  api.save(key, created.state, storage);
  const controller = api.createController(created.state, key, storage);
  const focusMoved = controller.focus(1);
  const focusIndex = controller.getIndex();
  const orderBeforeMove = controller.getState().orderIds.slice();
  const moved = controller.move(1);
  const afterMove = controller.getState();
  const restored = api.load(key, {}, storage);
  process.stdout.write(JSON.stringify({
    valid: controller.valid, focusMoved, focusIndex, orderBeforeMove,
    moved, afterMove, restored: restored.state
  }));
} else if (input.action === "lifecycle") {
  const context = { config: input.task, raw: input.raw };
  const identity = { taskId: input.task.id, scope: "scope-a" };
  const data = Object.create(null);
  const storage = {
    setItem: (key, value) => { data[key] = value; },
    getItem: key => Object.prototype.hasOwnProperty.call(data, key) ? data[key] : null,
    removeItem: key => { delete data[key]; }
  };
  const started = api.begin(parsed, identity, context, storage, {
    now: 1000, random: () => 0.5, shuffle: () => 0
  });
  const changed = api.moveTo(started.state, started.state.orderIds[0], started.state.orderIds.length - 1);
  const saved = api.save(started.key, changed.state, storage);
  const restored = api.restore(identity, context, storage);
  const different = api.restore(identity, { config: input.task, raw: input.raw + "\n|4~LIMIT" }, storage);
  process.stdout.write(JSON.stringify({
    started: { ok: started.ok, persisted: started.persisted, key: started.key },
    saved, restored: { ok: restored.ok, orderIds: restored.state && restored.state.orderIds },
    expectedOrder: changed.state.orderIds,
    different: { ok: different.ok, reason: different.reason }
  }));
} else if (input.action === "storage_failure") {
  const created = api.createAttempt(parsed, {
    taskId: input.task.id, attemptId: "attempt-failure", contextSignature: "context-failure"
  }, () => 0);
  const storage = {
    setItem: () => { throw new Error("quota exceeded"); },
    getItem: () => null, removeItem: () => {}
  };
  const controller = api.createController(created.state, "key", storage);
  const before = controller.getState().orderIds;
  const changed = controller.move(1);
  process.stdout.write(JSON.stringify({
    changed, before, after: controller.getState().orderIds
  }));
} else if (input.action === "result_controller") {
  function node() {
    const classes = Object.create(null);
    return {
      classList: {
        toggle: (name, enabled) => { classes[name] = Boolean(enabled); },
        contains: name => Boolean(classes[name])
      },
      attrs: {},
      setAttribute: function(name, value) { this.attrs[name] = value; },
      scrollIntoView: function() {}
    };
  }
  const rows = [node(), node(), node()];
  const controller = api.createResultController(rows);
  const moved = controller.moveResult(1);
  const index = controller.getFocusIndex();
  const stopped = controller.moveResult(3);
  process.stdout.write(JSON.stringify({
    moved, index, stopped,
    current: rows.map(row => row.attrs["aria-current"] || "false"),
    focused: rows.map(row => row.classList.contains("is-focused"))
  }));
} else {
  throw new Error("Unknown action");
}
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(TOKENIZER), str(PERSISTENCE), str(CONTENT), str(RUNTIME)],
            input=json.dumps({
                "action": action,
                "task": self.task,
                "raw": self.fields["Clauses"] if raw is None else raw,
            }),
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout)

    def test_parser_uses_numeric_canonical_order_not_source_row_order(self):
        result = self.run_runtime("parse")
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(result["canonicalIds"], ["row-2", "row-3", "row-1"])
        self.assertEqual(
            [item["display"] for item in result["items"]],
            ["FETCH FIRST 10 ROWS ONLY", "SELECT name", "FROM accounts"],
        )

    def test_parser_rejects_duplicate_and_invalid_numeric_positions(self):
        result = self.run_runtime("parse", self.fields["Clauses"] + "\n|1.0~Duplicate")
        self.assertFalse(result["valid"])
        self.assertIn("unique", result["errors"][0]["message"])
        invalid = self.fields["Clauses"].replace("|3~", "|NaN~", 1)
        self.assertFalse(self.run_runtime("parse", invalid)["valid"])

    def test_attempt_shuffles_ids_and_evaluation_checks_each_position(self):
        result = self.run_runtime("attempt")
        self.assertTrue(result["created"]["valid"])
        self.assertEqual(result["created"]["state"]["orderIds"], ["row-1", "row-3", "row-2"])
        self.assertFalse(result["evaluation"]["allCorrect"])
        self.assertEqual(
            [entry["status"] for entry in result["evaluation"]["positions"]],
            ["incorrect", "correct", "incorrect"],
        )
        self.assertEqual(result["evaluation"]["summary"]["correctPositions"], 1)

    def test_controller_separates_focus_from_move_and_persists_order(self):
        result = self.run_runtime("controller")
        self.assertTrue(result["valid"])
        self.assertTrue(result["focusMoved"])
        self.assertEqual(result["focusIndex"], 1)
        self.assertTrue(result["moved"])
        self.assertEqual(result["afterMove"]["orderIds"], result["restored"]["orderIds"])
        self.assertEqual(
            result["afterMove"]["orderIds"],
            result["orderBeforeMove"][:1] + result["orderBeforeMove"][2:] + result["orderBeforeMove"][1:2],
        )

    def test_front_back_lifecycle_restores_same_order_and_separates_changed_context(self):
        result = self.run_runtime("lifecycle")
        self.assertTrue(result["started"]["ok"])
        self.assertTrue(result["started"]["persisted"])
        self.assertTrue(result["saved"]["ok"])
        self.assertTrue(result["restored"]["ok"])
        self.assertEqual(result["restored"]["orderIds"], result["expectedOrder"])
        self.assertFalse(result["different"]["ok"])
        self.assertEqual(result["different"]["reason"], "missing")

    def test_storage_failure_does_not_change_visible_order(self):
        result = self.run_runtime("storage_failure")
        self.assertFalse(result["changed"])
        self.assertEqual(result["before"], result["after"])

    def test_result_controller_focus_has_bounds_and_aria_state(self):
        result = self.run_runtime("result_controller")
        self.assertTrue(result["moved"])
        self.assertEqual(result["index"], 1)
        self.assertFalse(result["stopped"])
        self.assertEqual(result["current"], ["false", "true", "false"])
        self.assertEqual(result["focused"], [False, True, False])

    def test_reorder_registers_v4_semantic_actions(self):
        self.assertEqual(self.run_runtime("actions"), [
            "reorder.item_focus_next",
            "reorder.item_focus_previous",
            "reorder.item_move_down",
            "reorder.item_move_up",
        ])


if __name__ == "__main__":
    unittest.main()
