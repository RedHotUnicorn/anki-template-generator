"""Node-backed tests for v4 component section and List User Actions."""

import json
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
RUNTIME_DIR = ROOT / "src" / "anki_template_generator" / "assets" / "runtime"


@unittest.skipUnless(shutil.which("node"), "Node.js is required for interaction runtime tests")
class V4InteractionRuntimeTests(unittest.TestCase):
    def test_active_list_and_card_section_actions_work_with_v4_components(self):
        script = r"""
const fs = require("fs");

class Element {
  constructor(tagName, className, rect) {
    this.tagName = String(tagName || "div").toUpperCase();
    this.className = className || "";
    this.rect = rect || { top: 0, bottom: 20 };
    this.attributes = {};
    this.children = [];
    this.listeners = {};
    this.map = {};
    this.parentNode = null;
    this.hidden = false;
    this.disabled = false;
    this.type = "";
    this._innerHTML = "";
    this._textContent = "";
  }
  get firstChild() { return this.children.length ? this.children[0] : null; }
  get innerHTML() { return this._innerHTML; }
  set innerHTML(value) { this._innerHTML = String(value == null ? "" : value); }
  get textContent() { return this._textContent; }
  set textContent(value) { this._textContent = String(value == null ? "" : value); }
  appendChild(child) {
    child.parentNode = this;
    this.children.push(child);
    return child;
  }
  removeChild(child) {
    const index = this.children.indexOf(child);
    if (index >= 0) this.children.splice(index, 1);
    child.parentNode = null;
    return child;
  }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  getAttribute(name) {
    return Object.prototype.hasOwnProperty.call(this.attributes, name)
      ? this.attributes[name] : null;
  }
  removeAttribute(name) { delete this.attributes[name]; }
  matches(selector) {
    return selector.split(",").some(part => {
      const current = part.trim();
      if (current.charAt(0) === ".") {
        return this.className.split(/\s+/).includes(current.slice(1));
      }
      if (current.toUpperCase() === this.tagName) return true;
      const match = current.match(/^\[([^\]=]+)(?:=["']?([^"']+)["']?)?\]$/);
      if (!match) return false;
      if (!Object.prototype.hasOwnProperty.call(this.attributes, match[1])) return false;
      return match[2] === undefined || this.attributes[match[1]] === match[2];
    });
  }
  querySelectorAll(selector) {
    const result = [];
    function visit(parent) {
      parent.children.forEach(child => {
        if (child.matches(selector)) result.push(child);
        visit(child);
      });
    }
    visit(this);
    return result;
  }
  querySelector(selector) { return this.map[selector] || null; }
  addEventListener(name, callback) {
    (this.listeners[name] || (this.listeners[name] = [])).push(callback);
  }
  click() {
    if (this.disabled) return;
    (this.listeners.click || []).forEach(callback => callback({ target: this }));
  }
  getBoundingClientRect() {
    return {
      top: this.rect.top, bottom: this.rect.bottom,
      height: this.rect.bottom - this.rect.top,
      left: 0, right: 320, width: 320
    };
  }
  scrollIntoView() { this.scrollCalls = (this.scrollCalls || 0) + 1; }
}

const root = new Element("main", "anki-component-card anki-component-card--front", {
  top: 0, bottom: 600
});
const relation = new Element("section", "atg-v4-relation", { top: 40, bottom: 110 });
relation.setAttribute("data-atg-v4-relation", "");
const content = new Element("section", "atg-v4-content", { top: 250, bottom: 350 });
content.setAttribute("data-atg-v4-content", "");
content.setAttribute("data-atg-v4-field", "Examples");
const reorder = new Element("section", "atg-v4-reorder", { top: 480, bottom: 560 });
reorder.setAttribute("data-atg-v4-reorder", "");
root.appendChild(relation);
root.appendChild(content);
root.appendChild(reorder);

const document = {
  createElement: tag => new Element(tag),
  querySelector: selector => {
    if (selector === ".anki-component-card--back") return null;
    if (selector === ".anki-component-card--front") return root;
    return null;
  },
  querySelectorAll: selector => root.querySelectorAll(selector),
  addEventListener: () => {}
};
global.document = document;
global.window = {
  document,
  innerHeight: 600,
  innerWidth: 320,
  getComputedStyle: () => ({ display: "block", visibility: "visible" }),
  addEventListener: () => {},
  requestAnimationFrame: callback => callback(),
  scrollBy: () => {}
};

// Load the interaction dispatcher and shared Table tokenizer first.
// Content auto-initializes against the DOM when its module is evaluated.
eval(fs.readFileSync(process.argv[1], "utf8"));
eval(fs.readFileSync(process.argv[2], "utf8"));

const source = new Element("template");
source.setAttribute("data-atg-v4-source", "");
source.innerHTML = "first|second|third";
const output = new Element("div");
output.setAttribute("data-atg-v4-output", "");
const controls = new Element("div");
controls.setAttribute("data-atg-v4-controls", "");
content.appendChild(source);
content.appendChild(output);
content.appendChild(controls);
content.map["[data-atg-v4-source]"] = source;
content.map["[data-atg-v4-output]"] = output;
content.map["[data-atg-v4-controls]"] = controls;
content.setAttribute("data-atg-v4-config", JSON.stringify({
  field: "Examples",
  shape: "list",
  separator: "|",
  role: "context",
  presentation: { mode: "step" }
}));

// Evaluating Content now sees the complete card structure and auto-initializes
// the component exactly as the generated Anki template does.
eval(fs.readFileSync(process.argv[3], "utf8"));
const api = window.AnkiTemplate;

// Audio replay must skip a hidden item in a v4 Content List and continue to
// the next visible v4 section. This exercises the shared runtime against
// v4 section roots rather than the older v3 component wrappers.
const hiddenAudioItem = new Element("li", "", { top: 260, bottom: 290 });
hiddenAudioItem.hidden = true;
const hiddenAudio = new Element("audio", "", { top: 265, bottom: 285 });
let hiddenAudioPlays = 0;
hiddenAudio.play = () => { hiddenAudioPlays += 1; };
hiddenAudioItem.appendChild(hiddenAudio);
output.children[0].appendChild(hiddenAudioItem);

const visibleAudioItem = new Element("div", "", { top: 490, bottom: 520 });
const visibleAudio = new Element("audio", "", { top: 495, bottom: 515 });
let visibleAudioPlays = 0;
visibleAudio.play = () => { visibleAudioPlays += 1; };
visibleAudioItem.appendChild(visibleAudio);
reorder.appendChild(visibleAudioItem);

const audioReplaySkipsHiddenAndFindsLaterSection = api.dispatchAction("audio.replay");
const hiddenAudioPlaysAfterReplay = hiddenAudioPlays;
const visibleAudioPlaysAfterReplay = visibleAudioPlays;
visibleAudio.hidden = true;
const audioReplayReturnsFalseWhenOnlyHiddenTargetsRemain = api.dispatchAction("audio.replay");

function visibleValue() {
  const list = output.children[0];
  return list && list.children[0] ? list.children[0].innerHTML : null;
}

const listPreviousAtStart = api.dispatchAction("list.active.previous");
const listNext = api.dispatchAction("list.active.next");
const afterNext = visibleValue();
const listNextAgain = api.dispatchAction("list.active.next");
const atLast = visibleValue();
const listNextAtEnd = api.dispatchAction("list.active.next");
const listPrevious = api.dispatchAction("list.active.previous");
const afterPrevious = visibleValue();

const sectionNext = api.dispatchAction("card.section_next");
const sectionNextTarget = reorder.scrollCalls || 0;
const reorderActive = reorder.getAttribute("data-atg-active-section");
const sectionPrevious = api.dispatchAction("card.section_previous");
const sectionPreviousTarget = content.scrollCalls || 0;
const contentActive = content.getAttribute("data-atg-active-section");

// A second Content List uses Expand presentation. Its button and active-list
// actions must share the same state, with no-op boundaries in both directions.
const expandContent = new Element("section", "atg-v4-content", { top: 560, bottom: 600 });
expandContent.setAttribute("data-atg-v4-content", "");
expandContent.setAttribute("data-atg-v4-field", "Mnemonics");
root.appendChild(expandContent);
const expandSource = new Element("template");
expandSource.setAttribute("data-atg-v4-source", "");
expandSource.innerHTML = "alpha|beta|gamma";
const expandOutput = new Element("div");
expandOutput.setAttribute("data-atg-v4-output", "");
const expandControls = new Element("div");
expandControls.setAttribute("data-atg-v4-controls", "");
expandContent.appendChild(expandSource);
expandContent.appendChild(expandOutput);
expandContent.appendChild(expandControls);
expandContent.map["[data-atg-v4-source]"] = expandSource;
expandContent.map["[data-atg-v4-output]"] = expandOutput;
expandContent.map["[data-atg-v4-controls]"] = expandControls;
expandContent.setAttribute("data-atg-v4-config", JSON.stringify({
  field: "Mnemonics",
  shape: "list",
  separator: "|",
  role: "hint",
  presentation: { mode: "expand", initial_visible: 1 }
}));
window.AnkiTemplateV4Content.initializeNode(expandContent);
const sectionNextToReorder = api.dispatchAction("card.section_next");
const sectionNextToExpand = api.dispatchAction("card.section_next");
const expandActive = expandContent.getAttribute("data-atg-active-section");
const expandedByAction = api.dispatchAction("list.active.next");
const countAfterActionExpand = expandOutput.children[0].children.length;
const labelAfterActionExpand = expandControls.children[0].textContent;
const collapsedByAction = api.dispatchAction("list.active.previous");
const countAfterActionCollapse = expandOutput.children[0].children.length;
const collapsedAtBoundary = api.dispatchAction("list.active.previous");
const expandToggle = expandControls.children[0];
expandToggle.click();
const countAfterButtonExpand = expandOutput.children[0].children.length;
const labelAfterButtonExpand = expandToggle.textContent;
expandToggle.click();
const countAfterButtonCollapse = expandOutput.children[0].children.length;
const labelAfterButtonCollapse = expandToggle.textContent;

process.stdout.write(JSON.stringify({
  audioReplaySkipsHiddenAndFindsLaterSection, hiddenAudioPlaysAfterReplay,
  visibleAudioPlaysAfterReplay, audioReplayReturnsFalseWhenOnlyHiddenTargetsRemain,
  listPreviousAtStart, listNext, afterNext, listNextAgain, atLast,
  listNextAtEnd, listPrevious, afterPrevious,
  sectionNext, sectionNextTarget, reorderActive,
  sectionPrevious, sectionPreviousTarget, contentActive,
  sectionNextToReorder, sectionNextToExpand, expandActive,
  expandedByAction, countAfterActionExpand, labelAfterActionExpand,
  collapsedByAction, countAfterActionCollapse, collapsedAtBoundary,
  countAfterButtonExpand, labelAfterButtonExpand,
  countAfterButtonCollapse, labelAfterButtonCollapse
}));
"""
        result = subprocess.run(
            [
                shutil.which("node"), "-e", script,
                str(RUNTIME_DIR / "interactions.js"),
                str(RUNTIME_DIR / "table_tokenizer.js"),
                str(RUNTIME_DIR / "content_v4.js"),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        state = json.loads(result.stdout)
        self.assertTrue(state["audioReplaySkipsHiddenAndFindsLaterSection"], state)
        self.assertEqual(state["hiddenAudioPlaysAfterReplay"], 0)
        self.assertEqual(state["visibleAudioPlaysAfterReplay"], 1)
        self.assertFalse(state["audioReplayReturnsFalseWhenOnlyHiddenTargetsRemain"])
        self.assertFalse(state["listPreviousAtStart"])
        self.assertTrue(state["listNext"], state)
        self.assertEqual(state["afterNext"], "second")
        self.assertTrue(state["listNextAgain"])
        self.assertEqual(state["atLast"], "third")
        self.assertFalse(state["listNextAtEnd"])
        self.assertTrue(state["listPrevious"])
        self.assertEqual(state["afterPrevious"], "second")
        self.assertTrue(state["sectionNext"])
        self.assertEqual(state["sectionNextTarget"], 1)
        self.assertEqual(state["reorderActive"], "true")
        self.assertTrue(state["sectionPrevious"])
        self.assertEqual(state["sectionPreviousTarget"], 1)
        self.assertEqual(state["contentActive"], "true")
        self.assertTrue(state["sectionNextToReorder"], state)
        self.assertTrue(state["sectionNextToExpand"], state)
        self.assertEqual(state["expandActive"], "true")
        self.assertTrue(state["expandedByAction"], state)
        self.assertEqual(state["countAfterActionExpand"], 3)
        self.assertEqual(state["labelAfterActionExpand"], "Show less")
        self.assertTrue(state["collapsedByAction"], state)
        self.assertEqual(state["countAfterActionCollapse"], 1)
        self.assertFalse(state["collapsedAtBoundary"])
        self.assertEqual(state["countAfterButtonExpand"], 3)
        self.assertEqual(state["labelAfterButtonExpand"], "Show less")
        self.assertEqual(state["countAfterButtonCollapse"], 1)
        self.assertEqual(state["labelAfterButtonCollapse"], "Show more")



if __name__ == "__main__":
    unittest.main()
