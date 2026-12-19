"""Node-backed tests for Activity attempt state and persistence."""

import json
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
ATTEMPT_PERSISTENCE_RUNTIME = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "attempt_persistence.js"
RUNTIME = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "activity_state.js"


@unittest.skipUnless(shutil.which("node"), "Node.js is required for Activity state tests")
class ActivityStateTests(unittest.TestCase):
    def run_state(self, payload):
        script = r"""
const fs = require("fs");
global.window = {};
eval(fs.readFileSync(process.argv[1], "utf8"));
eval(fs.readFileSync(process.argv[2], "utf8"));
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
  case "rich_round_trip": {
    const richSelection = JSON.parse(JSON.stringify(selection));
    richSelection.items[0].rich = '<img src="berlin.png">';
    richSelection.groups[0].rich = '<strong>Germany</strong>';
    const richCreated = api.create(richSelection, metadata);
    api.save("rich-attempt", richCreated.state, storage);
    result = api.load("rich-attempt", metadata, storage);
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
  case "lifecycle_round_trip": {
    const identity = { cardId: "12345", activityId: "cities-countries" };
    const context = { facts: "berlin~de|munich~de", direction: "source_to_target",
      selection: { mode: "random", count: 2 } };
    const started = api.begin(selection, identity, context, storage,
      { now: 1700000000000, random: () => 0.25 });
    const answered = api.setAnswer(started.state, "munich", ["de"]);
    api.save(started.key, answered.state, storage);
    result = { started, restored: api.restore(identity, context, storage) };
    break;
  }
  case "lifecycle_starts_fresh_attempt": {
    const identity = { cardId: "12345", activityId: "cities-countries" };
    const context = { facts: "same", selection: { mode: "all" } };
    const first = api.begin(selection, identity, context, storage,
      { now: 100, random: () => 0.1 });
    const answered = api.setAnswer(first.state, "munich", ["de"]);
    api.save(first.key, answered.state, storage);
    const second = api.begin(selection, identity, context, storage,
      { now: 200, random: () => 0.2 });
    const restored = api.restore(identity, context, storage);
    result = { firstId: first.state.attemptId, secondId: second.state.attemptId,
      answers: restored.state.answers, sameKey: first.key === second.key };
    break;
  }
  case "lifecycle_isolates_card_and_activity": {
    const context = { facts: "same" };
    const a = api.begin(selection, { cardId: "1", activityId: "activity-a" },
      context, storage, { now: 100, random: () => 0.1 });
    const b = api.begin(selection, { cardId: "2", activityId: "activity-a" },
      context, storage, { now: 100, random: () => 0.2 });
    const c = api.begin(selection, { cardId: "1", activityId: "activity-b" },
      context, storage, { now: 100, random: () => 0.3 });
    result = { keys: [a.key, b.key, c.key],
      allDistinct: new Set([a.key, b.key, c.key]).size === 3 };
    break;
  }
  case "lifecycle_context_mismatch": {
    const identity = { cardId: "12345", activityId: "cities-countries" };
    api.begin(selection, identity, { facts: "old" }, storage,
      { now: 100, random: () => 0.1 });
    result = api.restore(identity, { facts: "changed" }, storage);
    break;
  }
  case "lifecycle_missing": {
    result = api.restore({ cardId: "missing", activityId: "cities-countries" },
      { facts: "new" }, storage);
    break;
  }
  case "lifecycle_write_failure_clears_old": {
    const identity = { cardId: "12345", activityId: "cities-countries" };
    const context = { facts: "same" };
    const old = api.begin(selection, identity, context, storage,
      { now: 100, random: () => 0.1 });
    const failingStorage = {
      setItem() { throw new Error("quota exceeded"); },
      getItem(key) { return storage.getItem(key); },
      removeItem(key) { return storage.removeItem(key); }
    };
    const failed = api.begin(selection, identity, context, failingStorage,
      { now: 200, random: () => 0.2 });
    result = { old, failed, restored: api.restore(identity, context, storage) };
    break;
  }
  case "lifecycle_invalid_identity": {
    result = api.begin(selection, { activityId: "cities-countries" },
      { facts: "x" }, storage);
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
    const identity = { cardId: "legacy", activityId: "cities-countries" };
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
            [shutil.which("node"), "-e", script, str(ATTEMPT_PERSISTENCE_RUNTIME), str(RUNTIME)],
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

    def test_rich_dimension_content_survives_attempt_persistence(self):
        result = self.run_state({"action": "rich_round_trip"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["state"]["items"][0]["rich"], '<img src="berlin.png">')
        self.assertEqual(result["state"]["groups"][0]["rich"], '<strong>Germany</strong>')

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

    def test_attempt_lifecycle_restores_same_attempt_and_answers_on_back(self):
        result = self.run_state({"action": "lifecycle_round_trip"})
        self.assertTrue(result["started"]["ok"])
        self.assertTrue(result["started"]["persisted"])
        self.assertEqual(result["started"]["key"], result["restored"]["key"])
        self.assertTrue(result["restored"]["ok"])
        self.assertEqual(
            result["restored"]["state"]["attemptId"],
            result["started"]["state"]["attemptId"],
        )
        self.assertEqual(result["restored"]["state"]["answers"]["munich"], ["de"])

    def test_front_begin_always_replaces_previous_attempt_for_same_card(self):
        result = self.run_state({"action": "lifecycle_starts_fresh_attempt"})
        self.assertNotEqual(result["firstId"], result["secondId"])
        self.assertTrue(result["sameKey"])
        self.assertEqual(result["answers"], {"berlin": [], "munich": []})

    def test_attempt_storage_key_is_scoped_by_card_and_activity(self):
        result = self.run_state({"action": "lifecycle_isolates_card_and_activity"})
        self.assertTrue(result["allDistinct"])
        self.assertTrue(all(key.startswith("atg:activity:v1:") for key in result["keys"]))

    def test_back_restore_rejects_changed_context_and_missing_attempt(self):
        mismatch = self.run_state({"action": "lifecycle_context_mismatch"})
        missing = self.run_state({"action": "lifecycle_missing"})
        self.assertFalse(mismatch["ok"])
        self.assertEqual(mismatch["reason"], "context_mismatch")
        self.assertFalse(missing["ok"])
        self.assertEqual(missing["reason"], "missing")

    def test_failed_front_write_does_not_leave_previous_review_attempt(self):
        result = self.run_state({"action": "lifecycle_write_failure_clears_old"})
        self.assertTrue(result["old"]["ok"])
        self.assertFalse(result["failed"]["ok"])
        self.assertEqual(result["failed"]["reason"], "write_failed")
        self.assertFalse(result["restored"]["ok"])
        self.assertEqual(result["restored"]["reason"], "missing")

    def test_attempt_lifecycle_rejects_missing_card_identity(self):
        result = self.run_state({"action": "lifecycle_invalid_identity"})
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason"], "invalid_identity")

    def test_signature_is_stable_stronger_and_sensitive_to_context(self):
        result = self.run_state({"action": "signature"})
        self.assertEqual(result["first"], "fnv1a64-u16:27a47681021b163c")
        self.assertEqual(result["first"], result["reordered"])
        self.assertNotEqual(result["first"], result["changed"])

    def test_legacy_32_bit_attempt_signature_is_not_restored(self):
        result = self.run_state({"action": "legacy_signature_rejected"})
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason"], "context_mismatch")

    def test_remove_deletes_only_requested_attempt_key(self):
        result = self.run_state({"action": "remove"})
        self.assertTrue(result["removed"]["ok"])
        self.assertEqual(result["loaded"]["reason"], "missing")


if __name__ == "__main__":
    unittest.main()
