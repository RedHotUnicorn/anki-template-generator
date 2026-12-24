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

process.stdout.write(JSON.stringify({
  listPreviousAtStart, listNext, afterNext, listNextAgain, atLast,
  listNextAtEnd, listPrevious, afterPrevious,
  sectionNext, sectionNextTarget, reorderActive,
  sectionPrevious, sectionPreviousTarget, contentActive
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


if __name__ == "__main__":
    unittest.main()
