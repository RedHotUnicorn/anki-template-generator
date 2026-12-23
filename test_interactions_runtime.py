"""Focused tests for shared card interaction behavior."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
INTERACTION_RUNTIME = (
    ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "interactions.js"
)


@unittest.skipUnless(shutil.which("node"), "Node.js is required for interaction runtime tests")
class ActiveSectionIndicatorTests(unittest.TestCase):
    def test_marker_requires_multiple_rendered_components_without_disabling_navigation(self):
        script = r"""
const fs = require("fs");

class FakeElement {
  constructor(className, rect) {
    this.className = className || "";
    this.rect = rect || { top: 0, bottom: 20 };
    this.attributes = {};
    this.children = [];
    this.parentNode = null;
    this.hidden = false;
    this.textContent = "";
  }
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
    return selector === "[data-anki-list]"
      ? this.getAttribute("data-anki-list") !== null
      : selector === "[data-anki-hint]"
        ? this.getAttribute("data-anki-hint") !== null
        : false;
  }
  querySelectorAll(selector) {
    return this.children.filter(child => child.matches(selector));
  }
  querySelector() { return null; }
  addEventListener() {}
  getBoundingClientRect() {
    return {
      top: this.rect.top,
      bottom: this.rect.bottom,
      height: this.rect.bottom - this.rect.top,
      left: 0,
      right: 320,
      width: 320
    };
  }
}

const root = new FakeElement(
  "anki-component-card anki-component-card--front",
  { top: 0, bottom: 420 }
);
const control = new FakeElement("anki-field-list", { top: 40, bottom: 80 });
control.setAttribute("data-anki-list", "true");
control.setAttribute("data-anki-action-scope", "test-list");
const first = new FakeElement(
  "anki-component anki-component--regex-input",
  { top: 30, bottom: 130 }
);
first.appendChild(control);
const hidden = new FakeElement(
  "anki-component anki-component--hint",
  { top: 150, bottom: 220 }
);
hidden.hidden = true;
first.parentNode = root;
hidden.parentNode = root;
root.components = [first, hidden];
root.querySelectorAll = selector =>
  selector.split(",").some(part => part.trim() === ".anki-component")
    ? root.components : [];
root.getBoundingClientRect = function () {
  return { top: 0, bottom: 420, height: 420, left: 0, right: 320, width: 320 };
};

global.document = {
  querySelector: selector =>
    selector === ".anki-component-card--back" ? null
      : selector === ".anki-component-card--front" ? root : null,
  querySelectorAll: () => [],
  createElement: tagName => new FakeElement(tagName),
  addEventListener: () => {}
};
global.window = globalThis;
global.innerHeight = 600;
global.innerWidth = 320;
global.getComputedStyle = () => ({ display: "block", visibility: "visible" });
global.addEventListener = () => {};
global.requestAnimationFrame = callback => callback();

eval(fs.readFileSync(process.argv[1], "utf8"));
const api = globalThis.AnkiTemplate;
let navigationCalls = 0;
api.registerAction(control, "test-list.next", () => {
  navigationCalls += 1;
  return true;
});
const singleSectionAction = api.dispatchAction("list.active.next");
const markerOnSingle = first.getAttribute("data-atg-active-section");
const markerOnHidden = hidden.getAttribute("data-atg-active-section");

const second = new FakeElement(
  "anki-component anki-component--term",
  { top: 250, bottom: 350 }
);
second.parentNode = root;
root.components.push(second);
api.refreshInteractionDebug(true);

process.stdout.write(JSON.stringify({
  singleSectionAction,
  navigationCalls,
  markerOnSingle,
  markerOnHidden,
  markerAfterAddingSecond: first.getAttribute("data-atg-active-section"),
  markerOnSecond: second.getAttribute("data-atg-active-section"),
  markerStillAbsentOnHidden: hidden.getAttribute("data-atg-active-section")
}));
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(INTERACTION_RUNTIME)],
            capture_output=True,
            text=True,
            check=True,
        )
        state = json.loads(result.stdout)
        self.assertTrue(state["singleSectionAction"])
        self.assertEqual(state["navigationCalls"], 1)
        self.assertIsNone(state["markerOnSingle"])
        self.assertIsNone(state["markerOnHidden"])
        self.assertIsNone(state["markerAfterAddingSecond"])
        self.assertEqual(state["markerOnSecond"], "true")
        self.assertIsNone(state["markerStillAbsentOnHidden"])


if __name__ == "__main__":
    unittest.main()
