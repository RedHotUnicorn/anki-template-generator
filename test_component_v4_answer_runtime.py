"""Node-backed tests for Component Mode v4 Answer data and attempts."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PERSISTENCE = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "attempt_persistence.js"
CONTENT = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "content_v4.js"
RUNTIME = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "answer_v4.js"
EXAMPLE = ROOT / "examples" / "v4" / "05-answer-regex"


@unittest.skipUnless(shutil.which("node"), "Node.js is required for v4 Answer runtime tests")
class V4AnswerRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = json.loads((EXAMPLE / "template.json").read_text(encoding="utf-8"))
        cls.fields = json.loads((EXAMPLE / "note-fields.json").read_text(encoding="utf-8"))
        cls.task = {
            "id": cls.config["front"][0]["id"],
            "prompt": {"field": "Questions", "separator": "|"},
            "pattern": {"field": "AnswerRegex"},
        }

    def run_runtime(self, action, answer="Hund", raw_prompt=None, raw_pattern=None):
        script = r"""
const fs = require("fs");
const input = JSON.parse(fs.readFileSync(0, "utf8"));
global.window = {};
window.AnkiTemplate = { reportDiagnostic: () => {} };
eval(fs.readFileSync(process.argv[1], "utf8"));
eval(fs.readFileSync(process.argv[2], "utf8"));
eval(fs.readFileSync(process.argv[3], "utf8"));
const api = window.AnkiTemplateV4Answer;
const split = window.AnkiTemplateV4Content.splitList;
const parsed = api.parseData(input.task, input.prompt, input.pattern, split);
const metadata = { taskId: input.task.id, attemptId: "attempt-fixed", contextSignature: "context-fixed" };
if (input.action === "regex") {
  const values = input.cases.map(item => {
    try { return { result: api.matchesEntireInput(item.pattern, item.answer) }; }
    catch (error) { return { error: error.message }; }
  });
  process.stdout.write(JSON.stringify(values));
} else if (input.action === "attempt") {
  const created = api.createAttempt(parsed, metadata, () => 0.75);
  const updated = api.updateAnswer(created.state, input.answer);
  const evaluated = api.evaluateAttempt(updated.state, {
    taskId: input.task.id, prompts: parsed.prompts, pattern: parsed.pattern
  });
  process.stdout.write(JSON.stringify({ parsed, created, updated, evaluated }));
} else if (input.action === "lifecycle") {
  const storageData = Object.create(null);
  const storage = {
    setItem: (key, value) => { storageData[key] = value; },
    getItem: key => Object.prototype.hasOwnProperty.call(storageData, key) ? storageData[key] : null,
    removeItem: key => { delete storageData[key]; }
  };
  const identity = { cardId: "12345", taskId: input.task.id };
  const context = { config: input.task, prompt: input.prompt, pattern: input.pattern };
  const started = api.begin(parsed, identity, context, storage, { now: 100, random: () => 0.5 });
  const changed = api.updateAnswer(started.state, input.answer);
  const saved = window.AnkiTemplateAttemptPersistence.save(started.key, changed.state, api.validateAttempt, storage);
  const restored = api.restore(identity, context, parsed, storage);
  const changedContext = api.restore(identity, Object.assign({}, context, { pattern: input.pattern + "x" }), parsed, storage);
  process.stdout.write(JSON.stringify({
    started: { ok: started.ok, persisted: started.persisted },
    saved, restored: { ok: restored.ok, state: restored.state },
    changedContext: { ok: changedContext.ok, reason: changedContext.reason }
  }));
} else if (input.action === "failure") {
  const identity = { cardId: "12345", taskId: input.task.id };
  const context = { config: input.task, prompt: input.prompt, pattern: input.pattern };
  const storage = { setItem: () => { throw new Error("quota"); }, getItem: () => null, removeItem: () => {} };
  const started = api.begin(parsed, identity, context, storage, { now: 100, random: () => 0.5 });
  process.stdout.write(JSON.stringify({ ok: started.ok, reason: started.reason }));
} else {
  throw new Error("Unknown action");
}
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(PERSISTENCE), str(CONTENT), str(RUNTIME)],
            input=json.dumps({
                "action": action, "task": self.task,
                "prompt": self.fields["Questions"] if raw_prompt is None else raw_prompt,
                "pattern": self.fields["AnswerRegex"] if raw_pattern is None else raw_pattern,
                "answer": answer,
                "cases": [
                    {"pattern": "/^(der )?Hund$/i", "answer": "der Hund"},
                    {"pattern": "/^(der )?Hund$/i", "answer": "Hund"},
                    {"pattern": "/^cat$/", "answer": "a cat"},
                    {"pattern": "/[a-z]+/i", "answer": "CAT"},
                    {"pattern": "/[a-z]+/i", "answer": "CAT!"},
                    {"pattern": "/[/", "answer": "x"},
                    {"pattern": "/cat/z", "answer": "cat"},
                    {"pattern": "/cat/ii", "answer": "cat"},
                    {"pattern": "/cat/foo/", "answer": "cat"}
                ]
            }),
            capture_output=True, text=True, check=True
        )
        return json.loads(result.stdout)

    def test_regex_supports_delimited_flags_and_requires_entire_input(self):
        results = self.run_runtime("regex")
        self.assertTrue(results[0]["result"])
        self.assertTrue(results[1]["result"])
        self.assertFalse(results[2]["result"])
        self.assertTrue(results[3]["result"])
        self.assertFalse(results[4]["result"])
        self.assertIn("error", results[5])
        self.assertIn("error", results[6])
        self.assertIn("error", results[7])
        self.assertIn("error", results[8])

    def test_random_prompt_is_selected_and_attempt_stores_typed_answer(self):
        result = self.run_runtime("attempt", "Hund")
        self.assertTrue(result["created"]["valid"])
        self.assertEqual(result["created"]["state"]["promptIndex"], 1)
        self.assertEqual(result["updated"]["state"]["answer"], "Hund")
        self.assertEqual(result["evaluated"]["status"], "correct")
        self.assertEqual(result["evaluated"]["prompt"], "Translate “dog” into German.")

    def test_wrong_and_empty_answers_have_distinct_status(self):
        self.assertEqual(self.run_runtime("attempt", "cat")["evaluated"]["status"], "incorrect")
        self.assertEqual(self.run_runtime("attempt", "")["evaluated"]["status"], "unanswered")

    def test_invalid_regex_is_a_visible_evaluation_state_not_a_crash(self):
        result = self.run_runtime("attempt", "Hund", raw_pattern="/[/")
        self.assertEqual(result["evaluated"]["status"], "invalid_pattern")

    def test_front_back_lifecycle_restores_prompt_and_answer_and_context_isolated(self):
        result = self.run_runtime("lifecycle", "Hund")
        self.assertTrue(result["started"]["ok"])
        self.assertTrue(result["started"]["persisted"])
        self.assertTrue(result["saved"]["ok"])
        self.assertTrue(result["restored"]["ok"])
        self.assertEqual(result["restored"]["state"]["answer"], "Hund")
        self.assertFalse(result["changedContext"]["ok"])

    def test_storage_failure_is_reported_without_claiming_persistence(self):
        result = self.run_runtime("failure")
        self.assertFalse(result["ok"])


if __name__ == "__main__":
    unittest.main()
