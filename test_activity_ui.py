"""Node-backed tests for the Categorize controller state machine."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
STATE_RUNTIME = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "activity_state.js"
UI_RUNTIME = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "activity_ui.js"


@unittest.skipUnless(shutil.which("node"), "Node.js is required for Activity UI tests")
class ActivityUiControllerTests(unittest.TestCase):
    def run_controller(self):
        script = r"""
const fs = require("fs");
global.window = globalThis;
eval(fs.readFileSync(process.argv[1], "utf8"));
eval(fs.readFileSync(process.argv[2], "utf8"));
const stateApi = globalThis.AnkiTemplateActivityState;
const uiApi = globalThis.AnkiTemplateActivityUi;
const selection = {
  valid: true,
  direction: "source_to_target",
  itemSide: "source",
  groupSide: "target",
  mode: "all",
  count: 2,
  items: [
    { id: "berlin", display: "Berlin", correctGroupIds: ["germany", "europe"] },
    { id: "paris", display: "Paris", correctGroupIds: ["france", "europe"] }
  ],
  groups: [
    { id: "germany", display: "Germany", isDistractor: false },
    { id: "europe", display: "Europe", isDistractor: false },
    { id: "france", display: "France", isDistractor: false },
    { id: "spain", display: "Spain", isDistractor: true }
  ]
};
const created = stateApi.create(selection, {
  activityId: "city_categories",
  attemptId: "attempt-test",
  contextSignature: "context-test"
});
if (!created.valid) throw new Error(JSON.stringify(created.errors));
const stored = {};
const storage = {
  setItem: (key, value) => { stored[key] = value; },
  getItem: (key) => Object.prototype.hasOwnProperty.call(stored, key) ? stored[key] : null,
  removeItem: (key) => { delete stored[key]; }
};
const controller = uiApi.createController(created.state, "test-key", storage);
if (!controller.valid) throw new Error(controller.error);
const trace = {
  start: [controller.getQuestionIndex(), controller.getGroupIndex(), controller.getView()],
  firstQuestionPreviousAtBoundary: controller.moveQuestion(-1),
  groupPreviousAtBoundary: controller.moveGroup(-1)
};
controller.moveGroup(1);
controller.toggleFocusedGroup(); // Berlin -> Europe
controller.moveGroup(1);
controller.toggleFocusedGroup(); // Berlin -> France (intentionally extra)
trace.berlinAnswers = controller.getSelectedGroupIds();
controller.moveQuestion(1);
controller.moveGroup(-1);
controller.toggleFocusedGroup(); // Paris -> Europe
trace.parisAnswers = controller.getSelectedGroupIds();
controller.toggleOverview();
trace.overview = [controller.getView(), controller.getQuestionIndex(), controller.getGroupIndex()];
trace.navigationBlockedInOverview = controller.moveQuestion(1);
controller.toggleOverview();
trace.returned = [controller.getView(), controller.getQuestionIndex(), controller.getGroupIndex()];
controller.selectQuestion(0);
const evaluation = stateApi.evaluate(controller.getState());
trace.statuses = evaluation.items.map(item => item.status);
trace.persistedAnswers = JSON.parse(stored["test-key"]).answers;
const touchController = uiApi.createController(created.state, null, null);
touchController.toggleGroup("spain");
trace.touchFocusIndex = touchController.getGroupIndex();
trace.touchSelection = touchController.getSelectedGroupIds();
process.stdout.write(JSON.stringify(trace));
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(STATE_RUNTIME), str(UI_RUNTIME)],
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout)

    def test_controller_preserves_multi_match_answers_and_overview_position(self):
        result = self.run_controller()
        self.assertEqual(result["start"], [0, 0, "edit"])
        self.assertFalse(result["firstQuestionPreviousAtBoundary"])
        self.assertFalse(result["groupPreviousAtBoundary"])
        self.assertEqual(result["berlinAnswers"], ["europe", "france"])
        self.assertEqual(result["parisAnswers"], ["europe"])
        self.assertEqual(result["overview"], ["overview", 1, 1])
        self.assertFalse(result["navigationBlockedInOverview"])
        self.assertEqual(result["returned"], ["edit", 1, 1])
        self.assertEqual(result["statuses"], ["incorrect", "partial"])
        self.assertEqual(result["persistedAnswers"]["berlin"], ["europe", "france"])
        self.assertEqual(result["persistedAnswers"]["paris"], ["europe"])
        self.assertEqual(result["touchFocusIndex"], 3)
        self.assertEqual(result["touchSelection"], ["spain"])


if __name__ == "__main__":
    unittest.main()
