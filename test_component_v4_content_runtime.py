"""Node-backed tests for Component Mode v4 Content parsing and presentation."""

import json
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "content_v4.js"
TOKENIZER = ROOT / "src" / "anki_template_generator" / "assets" / "runtime" / "table_tokenizer.js"


@unittest.skipUnless(shutil.which("node"), "Node.js is required for v4 Content runtime tests")
class V4ContentRuntimeTests(unittest.TestCase):
    def run_runtime(self, payload):
        script = r"""
const fs = require("fs");
const input = JSON.parse(fs.readFileSync(0, "utf8"));
global.window = {};
eval(fs.readFileSync(process.argv[1], "utf8"));
eval(fs.readFileSync(process.argv[2], "utf8"));
const api = window.AnkiTemplateV4Content;
let result;
if (input.action === "split_list") {
  result = api.splitList(input.raw, input.separator);
} else if (input.action === "parse_table") {
  result = api.parseTable(input.raw, input.columns, input.rowSeparator || "\n|", input.columnSeparator || "~");
} else if (input.action === "sort") {
  result = api.orderItems(input.items, input.order, input.columns);
} else if (input.action === "presentation") {
  result = api.preparePresentation(input.items, input.presentation, input.columns, () => 0);
} else if (input.action === "table_columns") {
  result = api.tableColumns(input.columns, input.visible).map(column => column.name);
} else if (input.action === "humanize") {
  result = input.names.map(api.humanizeColumnName);
} else {
  throw new Error("Unknown test action");
}
process.stdout.write(JSON.stringify(result));
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(TOKENIZER), str(RUNTIME)],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout)

    def run_dom_runtime(self, config, raw):
        script = r"""
const fs = require("fs");
const input = JSON.parse(fs.readFileSync(0, "utf8"));

function Element(tagName) {
  this.tagName = String(tagName).toUpperCase();
  this.attributes = {};
  this.children = [];
  this.listeners = {};
  this.map = {};
  this._innerHTML = "";
  this._textContent = "";
  this.value = "";
  this.disabled = false;
  this.type = "";
}
Object.defineProperty(Element.prototype, "firstChild", {
  get: function () { return this.children.length ? this.children[0] : null; }
});
Object.defineProperty(Element.prototype, "innerHTML", {
  get: function () { return this._innerHTML; },
  set: function (value) {
    this._innerHTML = String(value == null ? "" : value);
    if (this.tagName === "TEXTAREA") this.value = this._innerHTML;
  }
});
Object.defineProperty(Element.prototype, "textContent", {
  get: function () { return this._textContent; },
  set: function (value) { this._textContent = String(value == null ? "" : value); }
});
Element.prototype.setAttribute = function (key, value) { this.attributes[key] = String(value); };
Element.prototype.getAttribute = function (key) {
  return Object.prototype.hasOwnProperty.call(this.attributes, key) ? this.attributes[key] : null;
};
Element.prototype.removeAttribute = function (key) { delete this.attributes[key]; };
Element.prototype.appendChild = function (child) { this.children.push(child); return child; };
Element.prototype.removeChild = function (child) {
  const index = this.children.indexOf(child);
  if (index >= 0) this.children.splice(index, 1);
  return child;
};
Element.prototype.addEventListener = function (name, callback) {
  (this.listeners[name] || (this.listeners[name] = [])).push(callback);
};
Element.prototype.click = function () {
  if (this.disabled) return;
  (this.listeners.click || []).forEach(callback => callback({ target: this }));
};
Element.prototype.querySelector = function (selector) { return this.map[selector] || null; };
Element.prototype.querySelectorAll = function () { return []; };

global.window = {
  document: {
    createElement: tag => new Element(tag),
    querySelectorAll: () => []
  },
  console: console
};
eval(fs.readFileSync(process.argv[1], "utf8"));
eval(fs.readFileSync(process.argv[2], "utf8"));

const section = new Element("section");
section.setAttribute("data-atg-v4-config", JSON.stringify(input.config));
section.setAttribute("data-atg-v4-field", input.config.field);
const source = new Element("template");
source.innerHTML = input.raw;
const output = new Element("div");
const controls = new Element("div");
section.map["[data-atg-v4-source]"] = source;
section.map["[data-atg-v4-output]"] = output;
section.map["[data-atg-v4-controls]"] = controls;
window.AnkiTemplateV4Content.initializeNode(section);

function listItems() {
  const list = output.children[0];
  return list ? list.children.map(item => item.innerHTML) : [];
}
function buttonByClass(className) {
  return controls.children.filter(item => item.className === className)[0];
}
let result;
if (input.action === "step") {
  const previous = buttonByClass("atg-v4-content__previous");
  const next = buttonByClass("atg-v4-content__next");
  const counter = controls.children.filter(item => item.className === "atg-v4-content__counter")[0];
  const initial = {
    items: listItems(),
    previousText: previous.textContent,
    nextText: next.textContent,
    previousLabel: previous.getAttribute("aria-label"),
    nextLabel: next.getAttribute("aria-label"),
    previousDisabled: previous.disabled,
    nextDisabled: next.disabled,
    counter: counter.textContent
  };
  next.click();
  const afterNext = { items: listItems(), counter: counter.textContent };
  previous.click();
  const afterPrevious = { items: listItems(), counter: counter.textContent };
  next.click();
  next.click();
  const atEnd = { items: listItems(), previousDisabled: previous.disabled, nextDisabled: next.disabled, counter: counter.textContent };
  result = { initial, afterNext, afterPrevious, atEnd };
} else if (input.action === "expand") {
  const button = buttonByClass("atg-v4-content__expand");
  const initial = { items: listItems(), text: button.textContent, expanded: button.getAttribute("aria-expanded") };
  button.click();
  const expanded = { items: listItems(), text: button.textContent, expanded: button.getAttribute("aria-expanded") };
  button.click();
  const collapsed = { items: listItems(), text: button.textContent, expanded: button.getAttribute("aria-expanded") };
  result = { initial, expanded, collapsed };
} else if (input.action === "table") {
  const table = output.children[0];
  const headings = table.children[0].children[0].children.map(item => item.textContent);
  const values = table.children[1].children.map(row => row.children.map(cell => cell.textContent));
  result = { headings, values };
} else {
  throw new Error("Unknown DOM test action");
}
process.stdout.write(JSON.stringify(result));
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(TOKENIZER), str(RUNTIME)],
            input=json.dumps({"config": config, "raw": raw, "action": config.pop("_test_action")}),
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout)

    def test_list_scanner_preserves_html_comments_attributes_and_open_tags(self):
        result = self.run_runtime({
            "action": "split_list",
            "raw": '<strong>one|two</strong> | <img src="a|b"> | <!-- x|y -->',
            "separator": "|",
        })
        self.assertEqual(
            result,
            [
                "<strong>one</strong>",
                "<strong>two</strong>",
                '<img src="a|b">',
                "<!-- x|y -->",
            ],
        )

    def test_list_scanner_handles_escaped_separator_and_backslash(self):
        result = self.run_runtime({
            "action": "split_list",
            "raw": r"left\|right | C:\\folder",
            "separator": "|",
        })
        self.assertEqual(result, ["left|right", "C:\\folder"])

    def test_table_parser_preserves_text_and_converts_typed_cells(self):
        columns = [
            {"name": "term", "type": "text"},
            {"name": "enabled", "type": "boolean"},
            {"name": "score", "type": "number"},
        ]
        result = self.run_runtime({
            "action": "parse_table",
            "raw": "| alpha\\~beta ~ TRUE ~ 12.50\n| gamma ~ false ~ -3e2",
            "columns": columns,
        })
        self.assertEqual(
            result,
            [
                {"term": "alpha~beta", "enabled": True, "score": "12.50"},
                {"term": "gamma", "enabled": False, "score": "-3e2"},
            ],
        )

    def test_table_parser_rejects_bad_width_and_invalid_typed_values(self):
        columns = [
            {"name": "enabled", "type": "boolean"},
            {"name": "score", "type": "number"},
        ]
        with self.assertRaises(subprocess.CalledProcessError) as caught:
            self.run_runtime({
                "action": "parse_table",
                "raw": "| yes ~ NaN",
                "columns": columns,
            })
        self.assertIn("must be 'true' or 'false'", caught.exception.stderr)

        with self.assertRaises(subprocess.CalledProcessError) as caught:
            self.run_runtime({
                "action": "parse_table",
                "raw": "| true ~ 1 ~ extra",
                "columns": columns,
            })
        self.assertIn("cells; expected 2", caught.exception.stderr)

    def test_numeric_table_sort_is_exact_for_values_above_javascript_safe_integer(self):
        columns = [{"name": "rank", "type": "number"}]
        items = [
            {"rank": "9007199254740993"},
            {"rank": "2.50"},
            {"rank": "-10"},
            {"rank": "9007199254740992"},
            {"rank": "2.5"},
        ]
        result = self.run_runtime({
            "action": "sort",
            "items": items,
            "columns": columns,
            "order": {"by": "rank", "direction": "asc"},
        })
        self.assertEqual(
            [item["rank"] for item in result],
            ["-10", "2.50", "2.5", "9007199254740992", "9007199254740993"],
        )

    def test_table_sort_supports_descending_and_show_columns_preserves_requested_order(self):
        columns = [
            {"name": "name", "type": "text"},
            {"name": "enabled", "type": "boolean"},
        ]
        sorted_rows = self.run_runtime({
            "action": "sort",
            "items": [
                {"name": "Alpha", "enabled": False},
                {"name": "Beta", "enabled": True},
            ],
            "columns": columns,
            "order": {"by": "enabled", "direction": "desc"},
        })
        self.assertEqual([row["name"] for row in sorted_rows], ["Beta", "Alpha"])
        visible = self.run_runtime({
            "action": "table_columns",
            "columns": columns,
            "visible": ["enabled", "name"],
        })
        self.assertEqual(visible, ["enabled", "name"])

    def test_expand_and_limit_presentation_apply_their_separate_bounds(self):
        items = ["a", "b", "c", "d"]
        expanded = self.run_runtime({
            "action": "presentation",
            "items": items,
            "presentation": {
                "mode": "expand",
                "initial_visible": 2,
                "display_limit": 3,
            },
        })
        self.assertEqual(expanded["items"], ["a", "b", "c"])
        self.assertEqual(expanded["visibleCount"], 2)
        self.assertTrue(expanded["hasOverflow"])

        limited = self.run_runtime({
            "action": "presentation",
            "items": items,
            "presentation": {"mode": "limit", "limit": 2},
        })
        self.assertEqual(limited["items"], ["a", "b"])
        self.assertEqual(limited["visibleCount"], 2)
        self.assertFalse(limited["hasOverflow"])

    def test_step_presentation_starts_at_one_record_without_wrapping(self):
        result = self.run_runtime({
            "action": "presentation",
            "items": ["a", "b", "c"],
            "presentation": {"mode": "step"},
        })
        self.assertEqual(result["mode"], "step")
        self.assertEqual(result["visibleCount"], 1)
        self.assertEqual(result["items"], ["a", "b", "c"])

    def test_step_controls_navigate_without_wrapping(self):
        config = {
            "field": "Examples",
            "shape": "list",
            "separator": "|",
            "role": "context",
            "presentation": {"mode": "step"},
            "_test_action": "step",
        }
        result = self.run_dom_runtime(config, "first|second|third")
        self.assertEqual(result["initial"], {
            "items": ["first"],
            "previousText": "‹",
            "nextText": "›",
            "previousLabel": "Previous item",
            "nextLabel": "Next item",
            "previousDisabled": True,
            "nextDisabled": False,
            "counter": "1 / 3",
        })
        self.assertEqual(result["afterNext"], {
            "items": ["second"],
            "counter": "2 / 3",
        })
        self.assertEqual(result["afterPrevious"], {
            "items": ["first"],
            "counter": "1 / 3",
        })
        self.assertEqual(result["atEnd"], {
            "items": ["third"],
            "previousDisabled": False,
            "nextDisabled": True,
            "counter": "3 / 3",
        })

    def test_expand_control_toggles_between_initial_and_full_visible_records(self):
        config = {
            "field": "Examples",
            "shape": "list",
            "separator": "|",
            "role": "context",
            "presentation": {
                "mode": "expand",
                "initial_visible": 1,
                "display_limit": 3,
            },
            "_test_action": "expand",
        }
        result = self.run_dom_runtime(config, "one|two|three|four")
        self.assertEqual(result["initial"], {
            "items": ["one"],
            "text": "Show more",
            "expanded": "false",
        })
        self.assertEqual(result["expanded"], {
            "items": ["one", "two", "three"],
            "text": "Show less",
            "expanded": "true",
        })
        self.assertEqual(result["collapsed"], {
            "items": ["one"],
            "text": "Show more",
            "expanded": "false",
        })

    def test_table_runtime_sorts_filters_columns_and_keeps_cell_markup_as_text(self):
        config = {
            "field": "Facts",
            "shape": "table",
            "columns": [
                {"name": "term", "type": "text"},
                {"name": "rank", "type": "number"},
            ],
            "row_separator": "\n|",
            "column_separator": "~",
            "presentation": {
                "order": {"by": "rank", "direction": "asc"},
                "show_columns": ["term"],
            },
            "_test_action": "table",
        }
        result = self.run_dom_runtime(
            config,
            "| <b>literal</b> ~ 20\n| next ~ 3",
        )
        self.assertEqual(result["headings"], ["Term"])
        self.assertEqual(result["values"], [["next"], ["<b>literal</b>"]])

    def test_table_identifier_headings_are_readable_without_changing_column_keys(self):
        result = self.run_runtime({
            "action": "humanize",
            "names": ["id", "source_id", "row_position", "short"],
        })
        self.assertEqual(result, ["ID", "Source ID", "Row Position", "Short"])


if __name__ == "__main__":
    unittest.main()
