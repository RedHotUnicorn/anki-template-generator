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

    def run_drag_interaction(self, finish_event):
        script = r"""
const fs = require("fs");
class FakeClassList {
  constructor(node) { this.node = node; }
  tokens() { return this.node.className.split(/\s+/).filter(Boolean); }
  contains(token) { return this.tokens().includes(token); }
  add(...tokens) {
    const current = this.tokens();
    tokens.forEach(token => { if (!current.includes(token)) current.push(token); });
    this.node.className = current.join(" ");
  }
  remove(...tokens) {
    this.node.className = this.tokens().filter(token => !tokens.includes(token)).join(" ");
  }
  toggle(token, force) {
    const shouldAdd = force === undefined ? !this.contains(token) : Boolean(force);
    if (shouldAdd) this.add(token); else this.remove(token);
    return shouldAdd;
  }
}
class FakeElement {
  constructor(tagName, ownerDocument) {
    this.tagName = tagName;
    this.ownerDocument = ownerDocument;
    this.attributes = {};
    this.children = [];
    this.parentNode = null;
    this.className = "";
    this.classList = new FakeClassList(this);
    this.listeners = {};
    this.textContent = "";
    this.value = "";
    this._top = 0;
  }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  getAttribute(name) {
    return Object.prototype.hasOwnProperty.call(this.attributes, name)
      ? this.attributes[name] : null;
  }
  appendChild(child) {
    child.parentNode = this;
    if (this.tagName === "ol" && child.getAttribute("data-atg-sequence-item") !== null) {
      child._top = this.children.length * 40;
    }
    this.children.push(child);
    return child;
  }
  removeChild(child) {
    const index = this.children.indexOf(child);
    if (index >= 0) this.children.splice(index, 1);
    child.parentNode = null;
    return child;
  }
  get firstChild() { return this.children[0] || null; }
  addEventListener(name, callback) {
    (this.listeners[name] || (this.listeners[name] = [])).push(callback);
  }
  dispatch(name, event) {
    (this.listeners[name] || []).forEach(callback => callback(Object.assign({
      type: name,
      preventDefault() {}
    }, event || {})));
  }
  setPointerCapture() {}
  getBoundingClientRect() { return { top: this._top, height: 20 }; }
  querySelectorAll(selector) {
    const matches = [];
    const predicate = selector === "[data-atg-sequence-item]"
      ? node => node.getAttribute("data-atg-sequence-item") !== null
      : selector.charAt(0) === "."
        ? node => node.classList.contains(selector.slice(1))
        : () => false;
    function visit(node) {
      node.children.forEach(child => {
        if (predicate(child)) matches.push(child);
        visit(child);
      });
    }
    visit(this);
    return matches;
  }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
}
const document = {
  createElement: tagName => new FakeElement(tagName, document),
  querySelectorAll: () => []
};
const mount = new FakeElement("div", document);
const fieldNode = { value: "| 1 ~ First\n| 2 ~ Second" };
const cardTypeNode = { value: "Basic" };
const cardRoot = { className: "anki-component-card--front atg-scope-0123456789abcdef" };
const config = { id: "drag-test" };
const host = {
  getAttribute: name => name === "data-atg-sequence-config" ? JSON.stringify(config) : null,
  querySelector: selector => {
    if (selector === "[data-atg-sequence-field]") return fieldNode;
    if (selector === "[data-atg-sequence-card-type]") return cardTypeNode;
    if (selector === "[data-atg-sequence-mount]") return mount;
    return null;
  },
  closest: () => cardRoot
};
document.querySelectorAll = selector =>
  selector === "[data-atg-sequence]" ? [host] : [];
global.window = globalThis;
global.document = document;
global.AnkiTemplate = { registerGlobalAction: () => true };
const initialState = {
  items: [\n    { id: "a", position: 1, display: "First" },\n    { id: "b", position: 2, display: "Second" },\n    { id: "c", position: 3, display: "Third" }\n  ],\n  orderIds: ["a", "b", "c"],
  selectedId: "a"
};
global.AnkiTemplateSequence = {
  parse: () => ({ valid: true, items: initialState.items })
};
global.AnkiTemplateSequenceState = {
  validate: () => ({ valid: true, errors: [] }),
  signature: () => "signature",
  begin: () => ({ ok: true, persisted: true, key: "attempt", state: initialState }),
  save: () => ({ ok: true }),
  select: (state, itemId) => ({
    valid: state.orderIds.includes(itemId),
    state: Object.assign({}, state, { selectedId: itemId })
  }),
  moveTo: (state, itemId, targetIndex) => {
    const orderIds = state.orderIds.filter(id => id !== itemId);
    orderIds.splice(Math.max(0, Math.min(targetIndex, orderIds.length)), 0, itemId);
    return {
      valid: true,
      state: Object.assign({}, state, { orderIds, selectedId: itemId })
    };
  }
};
eval(fs.readFileSync(process.argv[1], "utf8"));
const initialRows = mount.querySelectorAll("[data-atg-sequence-item]");
const rowA = initialRows.find(row => row.getAttribute("data-atg-sequence-item") === "a");
const targetRow = initialRows.find(row => row.getAttribute("data-atg-sequence-item") === "c");
const handle = rowA.querySelector(".atg-sequence__handle");
handle.dispatch("pointerdown", {
  isPrimary: true, button: 0, cancelable: true, pointerId: 7, clientY: 10
});
handle.dispatch("pointermove", { pointerId: 7, clientY: 60 });
const beforeFinish = {
  dragging: rowA.classList.contains("is-dragging"),
  dropTarget: targetRow.classList.contains("is-drop-target")
};
handle.dispatch(__FINISH_EVENT__, { pointerId: 7, clientY: 60 });
const currentRows = mount.querySelectorAll("[data-atg-sequence-item]");
const currentOrder = currentRows.map(row => row.getAttribute("data-atg-sequence-item"));
process.stdout.write(JSON.stringify({
  beforeFinish,
  originalRowClasses: {
    dragging: rowA.classList.contains("is-dragging"),
    dropTarget: targetRow.classList.contains("is-drop-target")
  },
  orderIds: host._atgSequenceController.getState().orderIds,
  renderedOrder: currentOrder,
  renderedHasDragMarkers: currentRows.some(row =>
    row.classList.contains("is-dragging") || row.classList.contains("is-drop-target")
  )
}));
""".replace("__FINISH_EVENT__", JSON.stringify(finish_event))
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(UI_RUNTIME)],
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout)

    def test_drag_cancellation_clears_transient_visual_state(self):
        for finish_event in ("pointercancel", "lostpointercapture"):
            with self.subTest(event=finish_event):
                result = self.run_drag_interaction(finish_event)
                self.assertEqual(result["beforeFinish"], {
                    "dragging": True,
                    "dropTarget": True,
                })
                self.assertEqual(result["originalRowClasses"], {
                    "dragging": False,
                    "dropTarget": False,
                })
                self.assertEqual(result["orderIds"], ["a", "b", "c"])

    def test_successful_drag_reorders_and_clears_transient_visual_state(self):
        result = self.run_drag_interaction("pointerup")
        self.assertEqual(result["beforeFinish"], {
            "dragging": True,
            "dropTarget": True,
        })
        self.assertEqual(result["originalRowClasses"], {
            "dragging": False,
            "dropTarget": False,
        })
        self.assertEqual(result["orderIds"], ["b", "a", "c"])
        self.assertEqual(result["renderedOrder"], ["b", "a", "c"])
        self.assertFalse(result["renderedHasDragMarkers"])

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
