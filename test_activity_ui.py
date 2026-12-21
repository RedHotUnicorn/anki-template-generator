"""Node-backed tests for the Categorize controller state machine."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
INTERACTION_RUNTIME = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "interactions.js"
ATTEMPT_PERSISTENCE_RUNTIME = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "attempt_persistence.js"
STATE_RUNTIME = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "activity_state.js"
UI_RUNTIME = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "activity_ui.js"
ACTIVITY_EXAMPLE_CONFIG = ROOT / "examples" / "activity_categorize" / "template.json"


@unittest.skipUnless(shutil.which("node"), "Node.js is required for Activity UI tests")
class ActivityUiControllerTests(unittest.TestCase):
    def run_controller(self):
        script = r"""
const fs = require("fs");
const backHost = {};
const backRoot = {
  querySelectorAll: (selector) =>
    selector === "[data-atg-categorize-reveal]" ? [backHost] : []
};
let frontRoot = null;
let backRootActive = true;
global.document = {
  querySelectorAll: () => [],
  querySelector: selector => {
    if (selector === ".anki-component-card--front") return frontRoot;
    if (selector === ".anki-component-card--back") return backRootActive ? backRoot : null;
    return null;
  }
};
global.AnkiTemplate = {};
global.window = globalThis;
eval(fs.readFileSync(process.argv[1], "utf8"));
eval(fs.readFileSync(process.argv[2], "utf8"));
eval(fs.readFileSync(process.argv[3], "utf8"));
eval(fs.readFileSync(process.argv[4], "utf8"));
const stateApi = globalThis.AnkiTemplateActivityState;
const uiApi = globalThis.AnkiTemplateActivityUi;
const interactions = globalThis.AnkiTemplate;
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

const frontHost = { _atgActivityController: controller };
frontRoot = {
  querySelector: selector =>
    selector === "[data-atg-categorize]" ? frontHost : null
};
backRootActive = false;
trace.frontGroupNext = interactions.dispatchAction("activity.group_next");
trace.frontGroupIndexAfterNext = controller.getGroupIndex();
trace.frontGroupPrevious = interactions.dispatchAction("activity.group_previous");
trace.frontGroupIndexAfterPrevious = controller.getGroupIndex();
frontRoot = null;
backRootActive = true;
const touchController = uiApi.createController(created.state, null, null);
touchController.toggleGroup("spain");
trace.touchFocusIndex = touchController.getGroupIndex();
trace.touchSelection = touchController.getSelectedGroupIds();

global.innerHeight = 100;
const resultBounds = [
  { top: -5, bottom: 45 },
  { top: 80, bottom: 125 },
  { top: 30, bottom: 75 }
];
const resultPanels = Array.from({ length: 3 }, (_, index) => ({
  className: "atg-activity__result-item",
  attributes: {},
  scrollCalls: [],
  setAttribute: function (name, value) { this.attributes[name] = value; },
  getBoundingClientRect: function () { return resultBounds[index]; },
  scrollIntoView: function (alignToTop) { this.scrollCalls.push(alignToTop); }
}));
const resultsController = uiApi.createResultController(resultPanels);
backHost._atgActivityResultsController = resultsController;
trace.backInitialFocus = [
  resultsController.getIndex(),
  resultPanels[0].attributes["aria-current"],
  resultPanels[0].className.includes("is-focused")
];
const availableActions = interactions.getAvailableActions();
trace.registeredActions = [
  "activity.group_previous",
  "activity.group_next",
  "activity.question_previous",
  "activity.question_next",
  "activity.answer_toggle",
  "activity.overview_toggle"
].map(name => availableActions.includes(name));
const publicHandler = function () { return true; };
trace.globalActionApiAvailable = typeof interactions.registerGlobalAction === "function";
trace.publicActionRegistered = interactions.registerGlobalAction("test.public", publicHandler);
trace.publicActionDispatched = interactions.dispatchAction("test.public");
trace.duplicateActionRejected =
  !interactions.registerGlobalAction("test.public", function () { return false; });
trace.invalidActionRejected =
  !interactions.registerGlobalAction(" ", publicHandler);
trace.duplicateDiagnostic = interactions.getDiagnostics().some(
  event => event.code === "GLOBAL_ACTION_ALREADY_REGISTERED"
);
trace.backPreviousAtBoundary = interactions.dispatchAction("activity.group_previous");
trace.backNext = interactions.dispatchAction("activity.group_next");
trace.backIndexAfterNext = resultsController.getIndex();
trace.backNextAgain = interactions.dispatchAction("activity.group_next");
trace.backNextAtBoundary = interactions.dispatchAction("activity.group_next");
trace.backPrevious = interactions.dispatchAction("activity.group_previous");
trace.backFinalIndex = resultsController.getIndex();
trace.backFocusedClasses = resultPanels.map(panel => panel.className.includes("is-focused"));
trace.backCurrentAttributes = resultPanels.map(panel => panel.attributes["aria-current"]);
trace.backScrollCalls = resultPanels.map(panel => panel.scrollCalls);

global.innerHeight = 200;
let mobileScrollY = 0;
const mobileScrollDeltas = [];
const mobileBounds = [
  { top: 10, bottom: 60 },
  { top: 70, bottom: 140 },
  { top: 120, bottom: 230 }
];
global.scrollBy = function (x, y) {
  mobileScrollY += y;
  mobileScrollDeltas.push(y);
  mobileBounds.forEach(bounds => {
    bounds.top -= y;
    bounds.bottom -= y;
  });
};
const mobilePanels = mobileBounds.map((bounds, index) => ({
  className: "atg-activity__result-item",
  setAttribute: function () {},
  getBoundingClientRect: function () { return bounds; },
  scrollIntoView: function () { throw new Error("bottom overlay should use window.scrollBy"); }
}));
const mobileResults = uiApi.createResultController(mobilePanels, { bottomInset: 96 });
mobileResults.moveResult(1);
mobileResults.moveResult(1);
trace.mobileBottomBarScroll = {
  deltas: mobileScrollDeltas,
  total: mobileScrollY,
  lastPanelTop: mobileBounds[2].top,
  lastPanelBottom: mobileBounds[2].bottom
};

// Exercise the real Anki User Action bridge, not only direct dispatchAction calls.
const frontActionController = uiApi.createController(created.state, null, null);
frontRoot = {
  querySelector: selector =>
    selector === "[data-atg-categorize]"
      ? { _atgActivityController: frontActionController }
      : null
};
backRootActive = false;
const exampleConfig = JSON.parse(fs.readFileSync(process.argv[5], "utf8"));
interactions.configureInteractions(exampleConfig.interaction);
const actionSlots = Object.keys(exampleConfig.interaction.user_actions)
  .sort((left, right) => Number(left) - Number(right));
trace.frontUserActionMappings = actionSlots.map(
  slot => exampleConfig.interaction.user_actions[slot]
);
trace.frontUserActionBridgeReady = actionSlots.map(
  slot => typeof global["userJs" + slot] === "function"
);
trace.frontBridgeGroupNext = global.userJs3();
trace.frontBridgeGroupIndexAfterNext = frontActionController.getGroupIndex();
trace.frontBridgeGroupPrevious = global.userJs2();
trace.frontBridgeGroupIndexAfterPrevious = frontActionController.getGroupIndex();
trace.frontBridgeGroupPreviousAtBoundary = global.userJs2();
trace.frontBridgeQuestionNext = global.userJs5();
trace.frontBridgeQuestionIndexAfterNext = frontActionController.getQuestionIndex();
trace.frontBridgeQuestionPrevious = global.userJs4();
trace.frontBridgeQuestionIndexAfterPrevious = frontActionController.getQuestionIndex();
trace.frontBridgeQuestionPreviousAtBoundary = global.userJs4();
trace.frontBridgeAnswerToggle = global.userJs7();
trace.frontBridgeSelectedGroupIds = frontActionController.getSelectedGroupIds();
trace.frontBridgeOverviewOpen = global.userJs8();
trace.frontBridgeViewDuringOverview = frontActionController.getView();
trace.frontBridgeAnswerBlockedInOverview = global.userJs7();
trace.frontBridgeOverviewClose = global.userJs8();
trace.frontBridgeViewAfterOverview = frontActionController.getView();
process.stdout.write(JSON.stringify(trace));
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(INTERACTION_RUNTIME), str(ATTEMPT_PERSISTENCE_RUNTIME), str(STATE_RUNTIME), str(UI_RUNTIME), str(ACTIVITY_EXAMPLE_CONFIG)],
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout)

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.trace = cls().run_controller()

    def test_state_preserves_multi_match_answers_and_overview_position(self):
        result = self.trace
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

    def test_front_actions_move_focus_and_touch_selection(self):
        result = self.trace
        self.assertEqual(result["touchFocusIndex"], 3)
        self.assertEqual(result["touchSelection"], ["spain"])
        self.assertTrue(result["frontGroupNext"])
        self.assertEqual(result["frontGroupIndexAfterNext"], 2)
        self.assertTrue(result["frontGroupPrevious"])
        self.assertEqual(result["frontGroupIndexAfterPrevious"], 1)

    def test_front_user_action_bridges_install_the_configured_example_slots(self):
        self.assertEqual(
            self.trace["frontUserActionMappings"],
            [
                "activity.group_previous",
                "activity.group_next",
                "activity.question_previous",
                "activity.question_next",
                "diagnostics.toggle",
                "activity.answer_toggle",
                "activity.overview_toggle",
            ],
        )
        self.assertEqual(self.trace["frontUserActionBridgeReady"], [True] * 7)

    def test_front_user_action_bridges_dispatch_to_the_front_controller(self):
        self.assertTrue(self.trace["frontBridgeGroupNext"])
        self.assertEqual(self.trace["frontBridgeGroupIndexAfterNext"], 1)
        self.assertTrue(self.trace["frontBridgeGroupPrevious"])
        self.assertEqual(self.trace["frontBridgeGroupIndexAfterPrevious"], 0)
        self.assertFalse(self.trace["frontBridgeGroupPreviousAtBoundary"])
        self.assertTrue(self.trace["frontBridgeQuestionNext"])
        self.assertEqual(self.trace["frontBridgeQuestionIndexAfterNext"], 1)
        self.assertTrue(self.trace["frontBridgeQuestionPrevious"])
        self.assertEqual(self.trace["frontBridgeQuestionIndexAfterPrevious"], 0)
        self.assertFalse(self.trace["frontBridgeQuestionPreviousAtBoundary"])
        self.assertTrue(self.trace["frontBridgeAnswerToggle"])
        self.assertEqual(self.trace["frontBridgeSelectedGroupIds"], ["germany"])
        self.assertTrue(self.trace["frontBridgeOverviewOpen"])
        self.assertEqual(self.trace["frontBridgeViewDuringOverview"], "overview")
        self.assertFalse(self.trace["frontBridgeAnswerBlockedInOverview"])
        self.assertTrue(self.trace["frontBridgeOverviewClose"])
        self.assertEqual(self.trace["frontBridgeViewAfterOverview"], "edit")

    def test_global_action_registration_and_activity_actions(self):
        result = self.trace
        self.assertTrue(result["globalActionApiAvailable"])
        self.assertTrue(result["publicActionRegistered"])
        self.assertTrue(result["publicActionDispatched"])
        self.assertTrue(result["duplicateActionRejected"])
        self.assertTrue(result["invalidActionRejected"])
        self.assertTrue(result["duplicateDiagnostic"])
        self.assertEqual(result["registeredActions"], [True] * 6)

    def test_back_result_navigation_updates_focus_marker_and_scroll(self):
        result = self.trace
        self.assertEqual(result["backInitialFocus"], [0, "true", True])
        self.assertFalse(result["backPreviousAtBoundary"])
        self.assertTrue(result["backNext"])
        self.assertEqual(result["backIndexAfterNext"], 1)
        self.assertTrue(result["backNextAgain"])
        self.assertFalse(result["backNextAtBoundary"])
        self.assertTrue(result["backPrevious"])
        self.assertEqual(result["backFinalIndex"], 1)
        self.assertEqual(result["backFocusedClasses"], [False, True, False])
        self.assertEqual(result["backCurrentAttributes"], ["false", "true", "false"])
        self.assertEqual(result["backScrollCalls"], [[True], [False, False], []])

    def test_back_result_scroll_reserves_mobile_bottom_bar_clearance(self):
        self.assertEqual(
            self.trace["mobileBottomBarScroll"],
            {
                "deltas": [36, 90],
                "total": 126,
                "lastPanelTop": -6,
                "lastPanelBottom": 104,
            },
        )


    def test_back_renderer_builds_matrix_and_falls_back_for_many_categories(self):
        script = r"""
const fs = require("fs");

class FakeElement {
  constructor(tagName, ownerDocument) {
    this.tagName = String(tagName).toUpperCase();
    this.ownerDocument = ownerDocument;
    this.children = [];
    this.attributes = {};
    this.className = "";
    this.textContent = "";
    this.innerHTML = "";
  }
  get firstChild() { return this.children.length ? this.children[0] : null; }
  appendChild(child) { this.children.push(child); return child; }
  removeChild(child) {
    const index = this.children.indexOf(child);
    if (index >= 0) this.children.splice(index, 1);
    return child;
  }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  getAttribute(name) {
    return Object.prototype.hasOwnProperty.call(this.attributes, name)
      ? this.attributes[name] : null;
  }
  addEventListener() {}
}

class FakeDocument {
  constructor() { this.hosts = []; }
  createElement(tagName) { return new FakeElement(tagName, this); }
  querySelectorAll(selector) {
    if (selector === "[data-atg-categorize-reveal]") return this.hosts;
    return [];
  }
}

function createFixture(groupCount) {
  const config = {
    id: "city_categories",
    item_label: "Cities",
    group_label: "Categories",
    facts_field: "CityCategories",
    source: { label: "Cities", dimension_field: "Cities" },
    target: {
      label: "Categories",
      dimension_field: "Categories",
      distractors_field: "CategoryDistractors"
    }
  };
  const fields = [
    { name: "CityCategories", value: "facts" },
    { name: "Cities", value: "city rows" },
    { name: "Categories", value: "category rows" },
    { name: "CategoryDistractors", value: "distractors" }
  ].map(field => {
    const node = new FakeElement("input", null);
    node.value = field.value;
    node.getAttribute = name =>
      name === "data-atg-activity-field" ? field.name : null;
    return node;
  });
  const carrierFields = {};
  fields.forEach(node => {
    carrierFields[node.getAttribute("data-atg-activity-field")] = node.value;
  });
  const context = {
    version: 1,
    activity: config,
    fields: carrierFields,
    cardType: ""
  };
  const scope = "atg-scope-render-test";
  const identity = {
    cardId: scope + ":" + globalThis.AnkiTemplateActivityState.signature(context),
    activityId: config.id
  };

  const groups = [
    { id: "germany", display: "Germany", isDistractor: false },
    { id: "europe", display: "Europe", isDistractor: false },
    { id: "bavaria", display: "Bavaria", isDistractor: false },
    { id: "france", display: "France", isDistractor: false },
    { id: "spain", display: "Spain", isDistractor: true }
  ];
  for (let index = groups.length; index < groupCount; index += 1) {
    groups.push({
      id: "extra-" + (index + 1),
      display: "Extra category " + (index + 1),
      isDistractor: true
    });
  }

  const selection = {
    valid: true,
    direction: "source_to_target",
    itemSide: "source",
    groupSide: "target",
    mode: "all",
    count: 3,
    items: [
      { id: "berlin", display: "Berlin", correctGroupIds: ["germany", "europe"] },
      { id: "munich", display: "Munich", correctGroupIds: ["germany", "europe", "bavaria"] },
      { id: "paris", display: "Paris", correctGroupIds: ["france", "europe"] }
    ],
    groups: groups
  };
  const created = globalThis.AnkiTemplateActivityState.create(selection, {
    activityId: config.id,
    attemptId: "attempt-render-test",
    contextSignature: globalThis.AnkiTemplateActivityState.signature(context)
  });
  if (!created.valid) throw new Error(JSON.stringify(created.errors));
  const state = created.state;
  state.answers.berlin = ["germany", "bavaria"];
  state.answers.munich = ["germany", "europe", "bavaria"];
  state.answers.paris = [];
  const stored = {};
  const storage = {
    setItem: (key, value) => { stored[key] = value; },
    getItem: key => Object.prototype.hasOwnProperty.call(stored, key) ? stored[key] : null,
    removeItem: key => { delete stored[key]; }
  };
  const storageKey = globalThis.AnkiTemplateActivityState.storageKey(identity);
  const saved = globalThis.AnkiTemplateActivityState.save(storageKey, state, storage);
  if (!saved.ok) throw new Error("Could not save result fixture.");

  const document = new FakeDocument();
  const mount = new FakeElement("div", document);
  const cardRoot = { className: "anki-component-card " + scope };
  const host = new FakeElement("div", document);
  host.getAttribute = name =>
    name === "data-atg-activity-config" ? JSON.stringify(config) : null;
  host.querySelector = selector =>
    selector === "[data-atg-activity-mount]" ? mount : null;
  host.querySelectorAll = selector =>
    selector === "[data-atg-activity-field]" ? fields : [];
  host.closest = selector => selector === ".anki-component-card" ? cardRoot : null;
  document.hosts.push(host);
  return { document, storage, mount };
}

function findByClass(node, className) {
  if (String(node.className || "").split(/\s+/).includes(className)) return node;
  for (const child of node.children || []) {
    const found = findByClass(child, className);
    if (found) return found;
  }
  return null;
}

function hasClass(node, className) {
  return String(node.className || "").split(/\s+/).includes(className);
}

eval(fs.readFileSync(process.argv[1], "utf8"));
eval(fs.readFileSync(process.argv[2], "utf8"));
globalThis.AnkiTemplate = {};
globalThis.AnkiTemplateActivity = {};

const small = createFixture(5);
globalThis.document = small.document;
globalThis.localStorage = small.storage;
eval(fs.readFileSync(process.argv[3], "utf8"));
const ui = globalThis.AnkiTemplateActivityUi;

function inspect(fixture) {
  const results = findByClass(fixture.mount, "atg-activity__results");
  const matrix = findByClass(fixture.mount, "atg-activity__result-matrix");
  const head = matrix.children.find(node => node.tagName === "THEAD");
  const body = matrix.children.find(node => node.tagName === "TBODY");
  const rows = body.children;
  return {
    manyGroups: hasClass(results, "atg-activity__results--many-groups"),
    groupCount: results.getAttribute("data-atg-group-count"),
    headerGroupCount: head.children[0].children.length - 1,
    rowCount: rows.length,
    berlinStates: rows[0].children.slice(1).map(cell => cell.getAttribute("data-state")),
    munichStates: rows[1].children.slice(1).map(cell => cell.getAttribute("data-state")),
    parisStates: rows[2].children.slice(1).map(cell => cell.getAttribute("data-state")),
    berlinGermanyLabel: rows[0].children[1].getAttribute("aria-label"),
    firstRowFocused: hasClass(rows[0], "is-focused") &&
      rows[0].getAttribute("aria-current") === "true",
    everyRowContainsEveryGroup: rows.every(row => row.children.length - 1 === Number(results.getAttribute("data-atg-group-count")))
  };
}

const smallResult = inspect(small);
const large = createFixture(20);
globalThis.document = large.document;
globalThis.localStorage = large.storage;
ui.initialize();
const largeResult = inspect(large);
process.stdout.write(JSON.stringify({ small: smallResult, large: largeResult }));
"""
        result = subprocess.run(
            [
                shutil.which("node"),
                "-e",
                script,
                str(ATTEMPT_PERSISTENCE_RUNTIME),
                str(STATE_RUNTIME),
                str(UI_RUNTIME),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        rendered = json.loads(result.stdout)
        small = rendered["small"]
        self.assertFalse(small["manyGroups"])
        self.assertEqual(small["groupCount"], "5")
        self.assertEqual(small["headerGroupCount"], 5)
        self.assertEqual(small["rowCount"], 3)
        self.assertEqual(
            small["berlinStates"],
            ["matched", "missed", "extra", "neutral", "neutral"],
        )
        self.assertEqual(
            small["munichStates"],
            ["matched", "matched", "matched", "neutral", "neutral"],
        )
        self.assertEqual(
            small["parisStates"],
            ["neutral", "missed", "neutral", "missed", "neutral"],
        )
        self.assertEqual(
            small["berlinGermanyLabel"],
            "Germany: Selected and correct",
        )
        self.assertTrue(small["firstRowFocused"])
        self.assertTrue(small["everyRowContainsEveryGroup"])

        large = rendered["large"]
        self.assertTrue(large["manyGroups"])
        self.assertEqual(large["groupCount"], "20")
        self.assertEqual(large["headerGroupCount"], 20)
        self.assertEqual(large["rowCount"], 3)
        self.assertEqual(len(large["berlinStates"]), 20)
        self.assertEqual(
            large["berlinStates"][:5],
            ["matched", "missed", "extra", "neutral", "neutral"],
        )
        self.assertTrue(large["firstRowFocused"])
        self.assertTrue(large["everyRowContainsEveryGroup"])


    def test_categorize_focus_has_no_left_rail(self):
        css = (
            ROOT
            / "src"
            / "anki_template_generator"
            / "assets"
            / "themes"
            / "editorial"
            / "activity.css"
        ).read_text(encoding="utf-8")
        self.assertNotIn("inset 3px 0 0", css)
        self.assertIn(".atg-activity__result-row.is-focused > th", css)
        self.assertIn(".atg-activity__option.is-focused", css)


if __name__ == "__main__":
    unittest.main()
