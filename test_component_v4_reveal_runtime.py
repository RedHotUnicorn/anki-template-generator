"""Node-backed behavior tests for the Component Mode v4 Reveal runtime."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
TOKENIZER = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "table_tokenizer.js"
CONTENT = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "content_v4.js"
RUNTIME = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "reveal_v4.js"
EXAMPLE = ROOT / "examples" / "v4" / "06-reveal"


@unittest.skipUnless(shutil.which("node"), "Node.js is required for v4 Reveal runtime tests")
class V4RevealRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = json.loads((EXAMPLE / "template.json").read_text(encoding="utf-8"))
        cls.fields = json.loads((EXAMPLE / "note-fields.json").read_text(encoding="utf-8"))
        task = cls.template["front"][0]
        descriptor = cls.template["field_content"][task["source"]["field"]]
        cls.config = {
            "id": task["id"],
            "source": {
                "field": task["source"]["field"],
                "separator": descriptor.get("separator", "|"),
            },
            "placeholder": task.get("placeholder", "?"),
            "behavior": task.get("behavior", "stop"),
            "order": task.get("order", "original"),
        }

    def run_runtime(self, action, raw=None, config=None, random_value=0.5):
        script = r"""
const fs = require("fs");
const input = JSON.parse(fs.readFileSync(0, "utf8"));
global.window = {};
eval(fs.readFileSync(process.argv[1], "utf8"));
eval(fs.readFileSync(process.argv[2], "utf8"));
eval(fs.readFileSync(process.argv[3], "utf8"));
const api = window.AnkiTemplateV4Reveal;
const parsed = api.parseData(input.config, input.raw, () => input.randomValue);
if (input.action === "parse") {
  process.stdout.write(JSON.stringify(parsed));
} else if (input.action === "controller") {
  const events = [];
  const controller = api.createController(parsed.items, parsed.behavior, state => events.push(state));
  const results = [];
  input.actions.forEach(name => results.push({ action: name, changed: controller[name](), state: controller.getState() }));
  process.stdout.write(JSON.stringify({ parsed, results, events }));
} else {
  throw new Error("Unknown action");
}
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(TOKENIZER), str(CONTENT), str(RUNTIME)],
            input=json.dumps({
                "action": action,
                "config": self.config if config is None else config,
                "raw": self.fields["Hints"] if raw is None else raw,
                "randomValue": random_value,
                "actions": ["next", "next", "next", "next", "previous", "previous", "previous"],
            }),
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout)

    def test_list_items_and_authored_html_are_preserved(self):
        result = self.run_runtime("parse", raw="<strong>First</strong>|Second")
        self.assertTrue(result["valid"])
        self.assertEqual(result["items"], ["<strong>First</strong>", "Second"])

    def test_stop_behavior_disables_forward_progress_at_the_last_item(self):
        result = self.run_runtime("controller")
        self.assertTrue(result["parsed"]["valid"])
        changes = [entry["changed"] for entry in result["results"]]
        self.assertEqual(changes, [True, True, True, False, True, True, False])
        self.assertEqual(
            [entry["state"]["index"] for entry in result["results"]],
            [0, 1, 2, 2, 1, 0, 0],
        )
        self.assertEqual(len(result["events"]), 5)

    def test_cycle_behavior_wraps_forward_but_previous_stops_at_the_first_item(self):
        config = dict(self.config, behavior="cycle")
        result = self.run_runtime("controller", config=config)
        states = result["results"]
        self.assertEqual(
            [entry["state"]["index"] for entry in states],
            [0, 1, 2, 0, 0, 0, 0],
        )
        self.assertEqual(
            [entry["changed"] for entry in states],
            [True, True, True, True, False, False, False],
        )

    def test_random_order_uses_the_shared_content_ordering(self):
        config = dict(self.config, order="random")
        result = self.run_runtime("parse", raw="One|Two|Three", config=config, random_value=0)
        self.assertTrue(result["valid"])
        self.assertEqual(result["items"], ["Two", "Three", "One"])

    def test_empty_list_is_valid_data_but_has_no_revealable_items(self):
        result = self.run_runtime("parse", raw=" |  | ")
        self.assertTrue(result["valid"])
        self.assertEqual(result["items"], [])

    def test_invalid_runtime_configuration_is_reported(self):
        invalid = dict(self.config, behavior="wrap")
        result = self.run_runtime("parse", config=invalid)
        self.assertFalse(result["valid"])
        self.assertEqual(result["errors"][0]["code"], "REVEAL_OPTIONS_INVALID")

    def test_missing_source_descriptor_or_separator_is_rejected(self):
        invalid = dict(self.config, source={"field": "Hints", "separator": ""})
        result = self.run_runtime("parse", config=invalid)
        self.assertFalse(result["valid"])
        self.assertEqual(result["errors"][0]["code"], "REVEAL_CONFIG_INVALID")


if __name__ == "__main__":
    unittest.main()
