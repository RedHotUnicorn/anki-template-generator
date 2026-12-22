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
const backHost = {};
let backRootActive = false;
const frontRoot = {
  className: "anki-component-card--front",
  querySelector: selector =>
    selector === "[data-atg-sequence]" ? sequenceHost : null,
  querySelectorAll: () => []
};
const backRoot = {
  className: "anki-component-card--back",
  querySelectorAll: selector =>
    selector === "[data-atg-sequence-reveal]" ? [backHost] : []
};
global.document = {
  querySelectorAll: () => [],
  querySelector: selector => {
    if (selector === ".anki-component-card--back") {
      return backRootActive ? backRoot : null;
    }
    if (selector === ".anki-component-card--front") {
      return backRootActive ? null : frontRoot;
    }
    return null;
  }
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

const makeResultPanel = (top, bottom) => ({
  className: "atg-sequence__result",
  attributes: {},
  scrollIntoViewCalls: [],
  setAttribute(name, value) { this.attributes[name] = value; },
  getBoundingClientRect() { return { top, bottom }; },
  scrollIntoView(alignToTop) { this.scrollIntoViewCalls.push(alignToTop); }
});
const resultPanels = [
  makeResultPanel(-5, 45),
  makeResultPanel(80, 125),
  makeResultPanel(30, 75)
];
global.innerHeight = 100;
const backScrollCalls = [];
global.scrollBy = (left, top) => backScrollCalls.push([left, top]);
const resultsController = uiApi.createResultController(resultPanels, { bottomInset: 96 });
backHost._atgSequenceResultsController = resultsController;
backRootActive = true;
trace.backInitialFocus = [
  resultsController.getIndex(),
  resultPanels[0].attributes["aria-current"],
  resultPanels[0].className.includes("is-focused")
];
trace.backFocusNext = interactions.dispatchAction("sequence.item_focus_next");
trace.backIndexAfterNext = resultsController.getIndex();
trace.backFocusNextAgain = interactions.dispatchAction("sequence.item_focus_next");
trace.backIndexAfterNextAgain = resultsController.getIndex();
trace.backFocusAtBoundary = interactions.dispatchAction("sequence.item_focus_next");
trace.backFocusPrevious = interactions.dispatchAction("sequence.item_focus_previous");
trace.backIndexAfterPrevious = resultsController.getIndex();
trace.backFocusPreviousAgain = interactions.dispatchAction("sequence.item_focus_previous");
trace.backIndexAtFirst = resultsController.getIndex();
trace.backFocusAtFirstBoundary = interactions.dispatchAction("sequence.item_focus_previous");
trace.backMoveActionRejected = interactions.dispatchAction("sequence.item_move_up");
trace.backFocusedClasses = resultPanels.map(panel => panel.className.includes("is-focused"));
trace.backCurrentAttributes = resultPanels.map(panel => panel.attributes["aria-current"]);
trace.backScrollCalls = backScrollCalls;
trace.backFirstPanelScrollCalls = resultPanels[0].scrollIntoViewCalls;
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

    def run_drag_interaction(self, finish_event, pointer_y=60, auto_scroll_frames=0, initial_scroll_y=0):
        script = (
            r"""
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
  getBoundingClientRect() { return { top: this._top - (globalThis.pageYOffset || 0), height: 20 }; }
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
globalThis.innerHeight = 100;
globalThis.pageYOffset = __INITIAL_SCROLL_Y__;
globalThis.__atgRafQueue = [];
globalThis.__atgRafId = 0;
globalThis.requestAnimationFrame = callback => {
  const id = ++globalThis.__atgRafId;
  globalThis.__atgRafQueue.push({ id, callback });
  return id;
};
globalThis.cancelAnimationFrame = id => {
  globalThis.__atgRafQueue = globalThis.__atgRafQueue.filter(frame => frame.id !== id);
};
globalThis.scrollBy = (x, y) => {
  globalThis.pageYOffset = Math.max(0, globalThis.pageYOffset + y);
};
globalThis.runAutoScrollFrames = count => {
  for (let index = 0; index < count; index += 1) {
    const frame = globalThis.__atgRafQueue.shift();
    if (!frame) break;
    frame.callback();
  }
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
  items: [
    { id: "a", position: 1, display: "First" },
    { id: "b", position: 2, display: "Second" },
    { id: "c", position: 3, display: "Third" }
  ],
  orderIds: ["a", "b", "c"],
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
handle.dispatch("pointermove", { pointerId: 7, clientY: __POINTER_Y__ });
globalThis.runAutoScrollFrames(__AUTO_SCROLL_FRAMES__);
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
  ),
  scrollY: globalThis.pageYOffset,
  pendingFrames: globalThis.__atgRafQueue.length
}));
""".replace("__FINISH_EVENT__", json.dumps(finish_event))
            .replace("__POINTER_Y__", str(pointer_y))
            .replace("__AUTO_SCROLL_FRAMES__", str(auto_scroll_frames))
            .replace("__INITIAL_SCROLL_Y__", str(initial_scroll_y))
        )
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

    def test_drag_auto_scrolls_down_near_viewport_bottom(self):
        result = self.run_drag_interaction(
            "pointerup", pointer_y=65, auto_scroll_frames=8
        )
        self.assertGreater(result["scrollY"], 0)
        self.assertEqual(result["orderIds"], ["b", "c", "a"])
        self.assertEqual(result["pendingFrames"], 0)

    def test_drag_cancellation_stops_active_auto_scroll(self):
        result = self.run_drag_interaction(
            "pointercancel", pointer_y=65, auto_scroll_frames=1
        )
        self.assertGreater(result["scrollY"], 0)
        self.assertEqual(result["orderIds"], ["a", "b", "c"])
        self.assertEqual(result["pendingFrames"], 0)

    def test_drag_auto_scrolls_up_near_viewport_top(self):
        result = self.run_drag_interaction(
            "pointerup", pointer_y=5, auto_scroll_frames=4, initial_scroll_y=80
        )
        self.assertLess(result["scrollY"], 80)
        self.assertGreaterEqual(result["scrollY"], 0)
        self.assertEqual(result["pendingFrames"], 0)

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

    def test_back_focus_actions_move_between_result_rows_and_scroll_into_view(self):
        result = self.run_controller()
        self.assertEqual(result["backInitialFocus"], [0, "true", True])
        self.assertTrue(result["backFocusNext"])
        self.assertEqual(result["backIndexAfterNext"], 1)
        self.assertTrue(result["backFocusNextAgain"])
        self.assertEqual(result["backIndexAfterNextAgain"], 2)
        self.assertFalse(result["backFocusAtBoundary"])
        self.assertTrue(result["backFocusPrevious"])
        self.assertEqual(result["backIndexAfterPrevious"], 1)
        self.assertTrue(result["backFocusPreviousAgain"])
        self.assertEqual(result["backIndexAtFirst"], 0)
        self.assertFalse(result["backFocusAtFirstBoundary"])
        self.assertFalse(result["backMoveActionRejected"])
        self.assertEqual(result["backFocusedClasses"], [True, False, False])
        self.assertEqual(result["backCurrentAttributes"], ["true", "false", "false"])
        self.assertEqual(result["backScrollCalls"], [[0, 121], [0, 71], [0, 121]])
        self.assertEqual(result["backFirstPanelScrollCalls"], [True, True])
        self.assertEqual(result["selectedAfterPublicFocus"], "row-2")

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


    def test_sequence_editorial_styles_keep_ordering_affordances_and_open_rows(self):
        css = (
            ROOT
            / "src"
            / "anki_template_generator"
            / "assets"
            / "themes"
            / "editorial"
            / "sequence.css"
        ).read_text(encoding="utf-8")
        self.assertIn("font-size: var(--atg-font-size-body-large);", css)
        self.assertIn('font-family: Georgia, "Times New Roman", serif;', css)
        self.assertIn("flex: 0 0 44px;", css)
        self.assertIn("touch-action: none;", css)
        self.assertIn("border-top-color: var(--atg-color-active-marker);", css)
        self.assertIn("border-bottom: 1px solid var(--atg-color-active-marker);", css)
        self.assertIn(".atg-sequence__row.is-drop-target", css)
        self.assertIn(".atg-sequence__result.is-focused", css)
        self.assertNotIn("border-radius: var(--atg-radius-card);", css)
        self.assertNotIn("border-radius: var(--atg-radius-panel);", css)
        self.assertNotIn("inset 3px 0 0", css)
        self.assertNotIn("border-left: 3px solid", css)
        self.assertIn("height: 8rem;", css)


if __name__ == "__main__":
    unittest.main()
