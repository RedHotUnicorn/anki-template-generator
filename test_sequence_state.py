"""Node-backed tests for Sequence ordered answers and attempt persistence."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SEQUENCE_RUNTIME = (
    ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "sequence.js"
)
ATTEMPT_PERSISTENCE_RUNTIME = (
    ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "attempt_persistence.js"
)
STATE_RUNTIME = (
    ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "sequence_state.js"
)


@unittest.skipUnless(shutil.which("node"), "Node.js is required for Sequence state tests")
class SequenceStateTests(unittest.TestCase):
    def run_state(self, payload):
        script = r"""
const fs = require("fs");
const input = JSON.parse(fs.readFileSync(0, "utf8"));
global.window = {};
eval(fs.readFileSync(process.argv[1], "utf8"));
eval(fs.readFileSync(process.argv[2], "utf8"));
eval(fs.readFileSync(process.argv[3], "utf8"));
const sequence = window.AnkiTemplateSequence;
const api = window.AnkiTemplateSequenceState;
const parsed = {
  valid: true,
  items: [
    { id: "row-1", position: 10, display: "SELECT" },
    { id: "row-2", position: 2, display: "WHERE" },
    { id: "row-3", position: 1, display: "FROM" }
  ],
  canonicalIds: ["row-3", "row-2", "row-1"]
};
const metadata = {
  activityId: "sql-clause-order",
  attemptId: "attempt-test",
  contextSignature: "context-test"
};
const created = api.create(parsed, metadata, () => 0);
if (!created.valid) throw new Error(JSON.stringify(created.errors));
const storage = {
  values: Object.create(null),
  setItem(key, value) { this.values[key] = String(value); },
  getItem(key) { return Object.prototype.hasOwnProperty.call(this.values, key) ? this.values[key] : null; },
  removeItem(key) { delete this.values[key]; }
};
let result;
switch (input.action) {
  case "create":
    result = created;
    break;
  case "select":
    result = api.select(created.state, "row-3");
    break;
  case "move":
    result = api.moveTo(created.state, "row-3", 0);
    break;
  case "move_invalid":
    result = api.moveTo(created.state, "row-3", 3);
    break;
  case "evaluate_correct": {
    const moved = api.moveTo(created.state, "row-3", 0);
    result = api.evaluate(moved.state);
    break;
  }
  case "evaluate_incorrect":
    result = api.evaluate(created.state);
    break;
  case "round_trip": {
    const moved = api.moveTo(created.state, "row-3", 0);
    api.save("attempt", moved.state, storage);
    result = api.load("attempt", metadata, storage);
    break;
  }
  case "context_mismatch": {
    api.save("attempt", created.state, storage);
    result = api.load("attempt", {
      activityId: metadata.activityId,
      contextSignature: "changed-context"
    }, storage);
    break;
  }
  case "begin_restore": {
    const identity = { cardId: "card-1", activityId: metadata.activityId };
    const context = { field: "1~A|2~B", columns: ["position", "value"] };
    const begun = api.begin(parsed, identity, context, storage,
      { now: 100, random: () => 0.25 });
    const moved = api.moveTo(begun.state, "row-3", 0);
    api.save(begun.key, moved.state, storage);
    result = { begun, restored: api.restore(identity, context, storage) };
    break;
  }
  case "begin_write_failure": {
    const identity = { cardId: "card-1", activityId: metadata.activityId };
    const context = { field: "same" };
    const failingStorage = {
      setItem() { throw new Error("quota exceeded"); },
      getItem() { return null; },
      removeItem() {}
    };
    result = api.begin(parsed, identity, context, failingStorage,
      { now: 100, random: () => 0.25 });
    break;
  }
  case "invalid_state": {
    const invalid = JSON.parse(JSON.stringify(created.state));
    invalid.orderIds[1] = invalid.orderIds[0];
    result = api.validate(invalid);
    break;
  }
  case "signature": {
    const context = {
      facts: "berlin~de|münchen~de",
      direction: "source_to_target",
      selection: { mode: "random", count: 2 }
    };
    const reordered = {
      selection: { count: 2, mode: "random" },
      facts: "berlin~de|münchen~de",
      direction: "source_to_target"
    };
    const changed = {
      facts: "berlin~de|münchen~de|hamburg~de",
      direction: "source_to_target",
      selection: { mode: "random", count: 2 }
    };
    result = {
      first: api.signature(context),
      reordered: api.signature(reordered),
      changed: api.signature(changed)
    };
    break;
  }
  case "legacy_signature_rejected": {
    const identity = { cardId: "legacy", activityId: "sql-clause-order" };
    const context = {
      facts: "berlin~de|münchen~de",
      direction: "source_to_target",
      selection: { mode: "random", count: 2 }
    };
    const legacy = JSON.parse(JSON.stringify(created.state));
    legacy.attemptId = "legacy-attempt";
    legacy.contextSignature = "92c9bebc";
    const key = api.storageKey(identity);
    api.save(key, legacy, storage);
    result = api.restore(identity, context, storage);
    break;
  }
  case "storage_key": {
    result = api.storageKey({ cardId: "card:1", activityId: "sql/order" });
    break;
  }
  case "remove": {
    api.save("attempt", created.state, storage);
    result = { removed: api.remove("attempt", storage), loaded: api.load("attempt", metadata, storage) };
    break;
  }
  default:
    throw new Error("Unknown test action");
}
process.stdout.write(JSON.stringify(result));
"""
        result = subprocess.run(
            [
                shutil.which("node"), "-e", script,
                str(SEQUENCE_RUNTIME), str(ATTEMPT_PERSISTENCE_RUNTIME), str(STATE_RUNTIME),
            ],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout)

    def test_create_stores_canonical_and_shuffled_orders_separately(self):
        result = self.run_state({"action": "create"})
        self.assertTrue(result["valid"], result.get("errors"))
        state = result["state"]
        self.assertEqual(state["canonicalIds"], ["row-3", "row-2", "row-1"])
        self.assertEqual(state["orderIds"], ["row-2", "row-3", "row-1"])
        self.assertEqual(state["selectedId"], "row-2")

    def test_select_and_move_preserve_stable_item_identity(self):
        selected = self.run_state({"action": "select"})
        self.assertTrue(selected["valid"])
        self.assertEqual(selected["state"]["selectedId"], "row-3")
        moved = self.run_state({"action": "move"})
        self.assertTrue(moved["valid"])
        self.assertEqual(moved["state"]["orderIds"], ["row-3", "row-2", "row-1"])
        self.assertEqual(moved["state"]["selectedId"], "row-3")

    def test_move_rejects_out_of_range_target(self):
        result = self.run_state({"action": "move_invalid"})
        self.assertFalse(result["valid"])
        self.assertEqual(result["errors"][0]["code"], "SEQUENCE_STATE_MOVE_INVALID")

    def test_evaluator_checks_each_submitted_position(self):
        correct = self.run_state({"action": "evaluate_correct"})
        self.assertTrue(correct["valid"])
        self.assertTrue(correct["allCorrect"])
        self.assertEqual(correct["summary"], {
            "totalPositions": 3,
            "correctPositions": 3,
            "incorrectPositions": 0,
        })
        self.assertEqual([item["status"] for item in correct["positions"]], [
            "correct", "correct", "correct"
        ])

        incorrect = self.run_state({"action": "evaluate_incorrect"})
        self.assertFalse(incorrect["allCorrect"])
        self.assertEqual(
            [item["status"] for item in incorrect["positions"]],
            ["incorrect", "incorrect", "correct"],
        )

    def test_attempt_round_trip_preserves_exact_order_and_selection(self):
        result = self.run_state({"action": "round_trip"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["state"]["orderIds"], ["row-3", "row-2", "row-1"])
        self.assertEqual(result["state"]["selectedId"], "row-3")
        self.assertEqual(result["state"]["canonicalIds"], ["row-3", "row-2", "row-1"])

    def test_changed_context_cannot_restore_an_old_attempt(self):
        result = self.run_state({"action": "context_mismatch"})
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason"], "context_mismatch")

    def test_signature_matches_shared_activity_fixture(self):
        result = self.run_state({"action": "signature"})
        self.assertEqual(result["first"], "fnv1a64-u16:27a47681021b163c")
        self.assertEqual(result["first"], result["reordered"])
        self.assertNotEqual(result["first"], result["changed"])

    def test_legacy_32_bit_attempt_signature_is_not_restored(self):
        result = self.run_state({"action": "legacy_signature_rejected"})
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason"], "context_mismatch")

    def test_front_begin_and_back_restore_use_the_same_attempt(self):
        result = self.run_state({"action": "begin_restore"})
        self.assertTrue(result["begun"]["ok"])
        self.assertTrue(result["begun"]["persisted"])
        self.assertTrue(result["restored"]["ok"])
        self.assertEqual(
            result["begun"]["state"]["attemptId"],
            result["restored"]["state"]["attemptId"],
        )
        self.assertEqual(
            result["restored"]["state"]["orderIds"],
            ["row-3", "row-2", "row-1"],
        )

    def test_failed_storage_write_prevents_starting_an_attempt(self):
        result = self.run_state({"action": "begin_write_failure"})
        self.assertFalse(result["ok"])
        self.assertFalse(result["persisted"])
        self.assertEqual(result["reason"], "write_failed")

    def test_duplicate_submitted_ids_are_invalid(self):
        result = self.run_state({"action": "invalid_state"})
        self.assertFalse(result["valid"])
        self.assertEqual(result["errors"][0]["code"], "SEQUENCE_STATE_ORDER_INVALID")

    def test_storage_key_keeps_sequence_namespace_and_encodes_identity(self):
        result = self.run_state({"action": "storage_key"})
        self.assertEqual(
            result,
            "atg:sequence:v1:card%3A1:sql%2Forder",
        )

    def test_remove_deletes_only_the_requested_attempt(self):
        result = self.run_state({"action": "remove"})
        self.assertTrue(result["removed"]["ok"])
        self.assertEqual(result["loaded"]["reason"], "missing")


if __name__ == "__main__":
    unittest.main()
