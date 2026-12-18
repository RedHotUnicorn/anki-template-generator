"""Node-backed tests for the Sequence controller and semantic actions."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
INTERACTION_RUNTIME = (
    ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "interactions.js"
)
SEQUENCE_RUNTIME = (
    ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "sequence.js"
)
ATTEMPT_PERSISTENCE_RUNTIME = (
    ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "attempt_persistence.js"
)
STATE_RUNTIME = (
    ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "sequence_state.js"
)
UI_RUNTIME = (
    ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "sequence_ui.js"
)


@unittest.skipUnless(shutil.which("node"), "Node.js is required for Sequence UI tests")
class SequenceUiControllerTests(unittest.TestCase):
    def run_controller(self):
        script = r"""
const fs = require("fs");
const sequenceHost = {};
const frontRoot = {
  className: "anki-component-card--front",
  querySelector: selector =>
    selector === "[data-atg-sequence]" ? sequenceHost : null,
  querySelectorAll: () => []
};
global.document = {
  querySelectorAll: () => [],
  querySelector: selector =>
    selector === ".anki-component-card--front" ? frontRoot : null
};
global.window = globalThis;
global.AnkiTemplate = {};
eval(fs.readFileSync(process.argv[1], "utf8"));
eval(fs.readFileSync(process.argv[2], "utf8"));
eval(fs.readFileSync(process.argv[3], "utf8"));
eval(fs.readFileSync(process.argv[4], "utf8"));
eval(fs.readFileSync(process.argv[5], "utf8"));
const sequenceApi = globalThis.AnkiTemplateSequence;
const stateApi = globalThis.AnkiTemplateSequenceState;
const uiApi = globalThis.AnkiTemplateSequenceUi;
const parsed = {
  valid: true,
  items: [
    { id: "row-1", position: 10, display: "SELECT" },
    { id: "row-2", position: 2, display: "WHERE" },
    { id: "row-3", position: 1, display: "FROM" }
  ],
  canonicalIds: ["row-3", "row-2", "row-1"]
};
const created = stateApi.create(parsed, {
  activityId: "sql-clause-order",
  attemptId: "attempt-ui",
  contextSignature: "context-ui"
}, () => 0);
const stored = {};
const storage = {
  setItem: (key, value) => { stored[key] = value; },
  getItem: (key) => Object.prototype.hasOwnProperty.call(stored, key) ? stored[key] : null,
  removeItem: (key) => { delete stored[key]; }
};
const controller = uiApi.createController(created.state, "ui-attempt", storage);
if (!controller.valid) throw new Error(controller.error);
sequenceHost._atgSequenceController = controller;
const trace = {
  startOrder: controller.getState().orderIds,
  startSelected: controller.getState().selectedId,
  focusPreviousAtBoundary: controller.focus(-1)
};
trace.focusNext = controller.focus(1);
trace.afterFocus = [controller.getIndex(), controller.getState().selectedId];
trace.moveUp = controller.move(-1);
trace.afterMoveUp = controller.getState().orderIds;
trace.selectedAfterMove = controller.getState().selectedId;
trace.moveDown = controller.move(1);
trace.afterMoveDown = controller.getState().orderIds;
trace.moveDownToLast = controller.move(1);
trace.afterMoveDownToLast = controller.getState().orderIds;
trace.moveDownAtBoundary = controller.move(1);
trace.focusNextAtBoundary = controller.focus(1);
trace.selectDifferent = controller.select("row-1");
trace.afterSelect = [controller.getIndex(), controller.getState().selectedId];
trace.persisted = JSON.parse(stored["ui-attempt"]);
const interactions = globalThis.AnkiTemplate;
const availableActions = interactions.getAvailableActions();
trace.registeredActions = [
  "sequence.item_focus_previous",
  "sequence.item_focus_next",
  "sequence.item_move_up",
  "sequence.item_move_down"
].map(name => availableActions.includes(name));
trace.publicFocusPrevious = interactions.dispatchAction("sequence.item_focus_previous");
trace.selectedAfterPublicFocus = controller.getState().selectedId;
process.stdout.write(JSON.stringify(trace));
"""
        result = subprocess.run(
            [
                shutil.which("node"), "-e", script,
                str(INTERACTION_RUNTIME), str(SEQUENCE_RUNTIME), str(ATTEMPT_PERSISTENCE_RUNTIME), str(STATE_RUNTIME), str(UI_RUNTIME),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout)

    def test_controller_focuses_and_moves_selected_item_independently(self):
        result = self.run_controller()
        self.assertEqual(result["startOrder"], ["row-2", "row-3", "row-1"])
        self.assertEqual(result["startSelected"], "row-2")
        self.assertFalse(result["focusPreviousAtBoundary"])
        self.assertTrue(result["focusNext"])
        self.assertEqual(result["afterFocus"], [1, "row-3"])
        self.assertTrue(result["moveUp"])
        self.assertEqual(result["afterMoveUp"], ["row-3", "row-2", "row-1"])
        self.assertEqual(result["selectedAfterMove"], "row-3")
        self.assertTrue(result["moveDown"])
        self.assertEqual(result["afterMoveDown"], ["row-2", "row-3", "row-1"])
        self.assertTrue(result["moveDownToLast"])
        self.assertEqual(result["afterMoveDownToLast"], ["row-2", "row-1", "row-3"])
        self.assertFalse(result["moveDownAtBoundary"])
        self.assertFalse(result["focusNextAtBoundary"])

    def test_selection_and_every_successful_move_are_persisted(self):
        result = self.run_controller()
        self.assertTrue(result["selectDifferent"])
        self.assertEqual(result["afterSelect"], [1, "row-1"])
        self.assertEqual(
            result["persisted"]["orderIds"],
            ["row-2", "row-1", "row-3"],
        )
        self.assertEqual(result["persisted"]["selectedId"], "row-1")

    def test_sequence_user_action_names_are_registered(self):
        result = self.run_controller()
        self.assertEqual(result["registeredActions"], [True, True, True, True])
        self.assertTrue(result["publicFocusPrevious"])
        self.assertEqual(result["selectedAfterPublicFocus"], "row-2")


if __name__ == "__main__":
    unittest.main()
