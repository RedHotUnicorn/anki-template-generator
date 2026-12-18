"""Node-backed tests for Activity attempt state and persistence."""

import json
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "activity_state.js"


@unittest.skipUnless(shutil.which("node"), "Node.js is required for Activity state tests")
class ActivityStateTests(unittest.TestCase):
    def run_state(self, payload):
        script = r"""
const fs = require("fs");
global.window = {};
eval(fs.readFileSync(process.argv[1], "utf8"));
const api = window.AnkiTemplateActivityState;
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const selection = {
  valid: true,
  direction: "source_to_target",
  itemSide: "source",
  groupSide: "target",
  mode: "random",
  items: [
    { id: "berlin", display: "Berlin", correctGroupIds: ["de"] },
    { id: "munich", display: "Munich", correctGroupIds: ["de", "bavaria"] }
  ],
  groups: [
    { id: "de", display: "Germany", isDistractor: false },
    { id: "bavaria", display: "Bavaria", isDistractor: false },
    { id: "es", display: "Spain", isDistractor: true }
  ]
};
const metadata = {
  activityId: "cities-countries",
  attemptId: "attempt-1",
  contextSignature: "source-v1"
};
const created = api.create(selection, metadata);
const storage = {
  values: Object.create(null),
  setItem(key, value) { this.values[key] = String(value); },
  getItem(key) { return Object.prototype.hasOwnProperty.call(this.values, key) ? this.values[key] : null; },
  removeItem(key) { delete this.values[key]; }
};
let result;
switch (input.action) {
  case "create": result = created; break;
  case "answer": result = api.setAnswer(created.state, "munich", ["bavaria", "de", "bavaria"]); break;
  case "invalid_answer": result = api.setAnswer(created.state, "munich", ["unknown"]); break;
  case "round_trip": {
    const answered = api.setAnswer(created.state, "munich", ["bavaria", "de"]);
    api.save("attempt", answered.state, storage);
    result = api.load("attempt", metadata, storage);
    break;
  }
  case "context_mismatch": {
    api.save("attempt", created.state, storage);
    result = api.load("attempt", { activityId: "cities-countries", contextSignature: "source-v2" }, storage);
    break;
  }
  case "corrupt": {
    storage.values.attempt = "{";
    result = api.load("attempt", metadata, storage);
    break;
  }
  case "missing": result = api.load("attempt", metadata, storage); break;
  case "evaluate_partial": {
    const answered = api.setAnswer(created.state, "munich", ["de"]);
    result = api.evaluate(answered.state);
    break;
  }
  case "evaluate_complete": {
    const first = api.setAnswer(created.state, "berlin", ["de"]);
    const second = api.setAnswer(first.state, "munich", ["de", "bavaria"]);
    result = api.evaluate(second.state);
    break;
  }
  case "evaluate_incorrect": {
    const answered = api.setAnswer(created.state, "munich", ["de", "es"]);
    result = api.evaluate(answered.state);
    break;
  }
  case "evaluate_invalid": {
    const invalid = JSON.parse(JSON.stringify(created.state));
    invalid.items[0].correctGroupIds = ["unknown"];
    result = api.evaluate(invalid);
    break;
  }
  case "signature": result = [api.signature({ b: 2, a: 1 }), api.signature({ a: 1, b: 2 })]; break;
  case "remove": {
    api.save("attempt", created.state, storage);
    const removed = api.remove("attempt", storage);
    result = { removed, loaded: api.load("attempt", metadata, storage) };
    break;
  }
  default: throw new Error("Unknown test action");
}
process.stdout.write(JSON.stringify(result));
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(RUNTIME)],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout)

    def test_create_freezes_direction_order_and_many_to_many_relations(self):
        result = self.run_state({"action": "create"})
        self.assertTrue(result["valid"], result.get("errors"))
        state = result["state"]
        self.assertEqual(state["direction"], "source_to_target")
        self.assertEqual([item["id"] for item in state["items"]], ["berlin", "munich"])
        self.assertEqual(state["items"][1]["correctGroupIds"], ["de", "bavaria"])
        self.assertEqual(state["answers"], {"berlin": [], "munich": []})

    def test_answers_allow_multiple_groups_and_deduplicate_assignments(self):
        result = self.run_state({"action": "answer"})
        self.assertTrue(result["valid"])
        self.assertEqual(result["state"]["answers"]["munich"], ["bavaria", "de"])

    def test_answer_rejects_group_not_in_attempt(self):
        result = self.run_state({"action": "invalid_answer"})
        self.assertFalse(result["valid"])
        self.assertEqual(result["errors"][0]["code"], "ACTIVITY_STATE_ANSWER_UNKNOWN_GROUP")

    def test_save_and_load_preserve_exact_attempt_and_answers(self):
        result = self.run_state({"action": "round_trip"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["state"]["answers"]["munich"], ["bavaria", "de"])
        self.assertEqual([group["id"] for group in result["state"]["groups"]], ["de", "bavaria", "es"])

    def test_context_signature_mismatch_does_not_restore_stale_attempt(self):
        result = self.run_state({"action": "context_mismatch"})
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason"], "context_mismatch")

    def test_corrupt_json_and_missing_state_are_distinguished(self):
        self.assertEqual(self.run_state({"action": "corrupt"})["reason"], "invalid_json")
        self.assertEqual(self.run_state({"action": "missing"})["reason"], "missing")

    def test_evaluation_distinguishes_partial_and_unanswered_items(self):
        result = self.run_state({"action": "evaluate_partial"})
        self.assertTrue(result["valid"], result.get("errors"))
        self.assertFalse(result["allCorrect"])
        self.assertEqual(
            [item["status"] for item in result["items"]],
            ["unanswered", "partial"],
        )
        self.assertEqual(result["items"][1]["matchedGroupIds"], ["de"])
        self.assertEqual(result["items"][1]["missingGroupIds"], ["bavaria"])
        self.assertEqual(result["summary"]["matchedCorrectLinks"], 1)
        self.assertEqual(result["summary"]["missingCorrectLinks"], 2)

    def test_evaluation_requires_every_many_to_many_link_and_no_extras(self):
        result = self.run_state({"action": "evaluate_complete"})
        self.assertTrue(result["valid"], result.get("errors"))
        self.assertTrue(result["allCorrect"])
        self.assertEqual([item["status"] for item in result["items"]], ["correct", "correct"])
        self.assertEqual(result["summary"]["totalCorrectLinks"], 3)
        self.assertEqual(result["summary"]["matchedCorrectLinks"], 3)
        self.assertEqual(result["summary"]["missingCorrectLinks"], 0)
        self.assertEqual(result["summary"]["incorrectLinks"], 0)

    def test_evaluation_marks_extra_or_wrong_group_as_incorrect(self):
        result = self.run_state({"action": "evaluate_incorrect"})
        self.assertTrue(result["valid"], result.get("errors"))
        self.assertFalse(result["allCorrect"])
        self.assertEqual(result["items"][1]["status"], "incorrect")
        self.assertEqual(result["items"][1]["matchedGroupIds"], ["de"])
        self.assertEqual(result["items"][1]["missingGroupIds"], ["bavaria"])
        self.assertEqual(result["items"][1]["incorrectGroupIds"], ["es"])
        self.assertEqual(result["summary"]["incorrectLinks"], 1)

    def test_evaluation_rejects_an_invalid_attempt_state(self):
        result = self.run_state({"action": "evaluate_invalid"})
        self.assertFalse(result["valid"])
        self.assertEqual(result["errors"][0]["code"], "ACTIVITY_STATE_RELATION_INVALID")

    def test_signature_is_independent_of_object_key_order(self):
        first, second = self.run_state({"action": "signature"})
        self.assertEqual(first, second)

    def test_remove_deletes_only_requested_attempt_key(self):
        result = self.run_state({"action": "remove"})
        self.assertTrue(result["removed"]["ok"])
        self.assertEqual(result["loaded"]["reason"], "missing")


if __name__ == "__main__":
    unittest.main()
