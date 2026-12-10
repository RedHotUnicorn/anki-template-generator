#!/usr/bin/env python3

import argparse
import csv
import hashlib
import html
import json
import re
import sys
import unicodedata
from pathlib import Path

SCHEMA_VERSION = 1
FIELD_TYPES = {"text", "image", "audio", "cloze"}
CONTENT_FORMATS = {"json"}
NOTE_ID_FIELD = "_note_id"
MAX_NOTE_ID_LENGTH = 256
MODEL_ID_PREFIX = 1 << 61
MODEL_ID_MASK = MODEL_ID_PREFIX - 1
DECK_ID_PREFIX = 1 << 62
DECK_ID_MASK = DECK_ID_PREFIX - 1
MODEL_KEY_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
FIELD_ROLES = {
    "term",
    "translation",
    "pronunciation",
    "transcription",
    "example",
    "mnemonic",
    "grammar",
    "definition",
    "note",
}
ROLE_COMPONENTS = {
    "term": "primary",
    "translation": "translation",
    "mnemonic": "callout",
}
SIDES = {"front", "back", "both"}
FIELD_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
CLOZE_OPEN_RE = re.compile(r"\{\{c([1-9][0-9]*)::")
CUSTOM_HTML_FILTERS = {"cloze", "furigana", "hint", "kanji", "text", "type"}
CUSTOM_HTML_SPECIAL_FIELDS = {
    "Card",
    "CardFlag",
    "Deck",
    "FrontSide",
    "Subdeck",
    "Tags",
    "Type",
}
CUSTOM_HTML_TOKEN_RE = re.compile(r"\{\{(.*?)\}\}", re.DOTALL)
CUSTOM_HTML_TTS_RE = re.compile(r"^tts\s+[^:]+:(.+)$", re.DOTALL)
COMPONENT_TYPES = {"term", "definition_list", "example_list", "mnemonic"}
COMPONENT_LIST_TYPES = {"definition_list", "example_list", "mnemonic"}
ANKI_TEMPLATE_JS_BOOTSTRAP = r"""
(function () {
  window.AnkiTemplate = window.AnkiTemplate || {};
  var bindings = window.AnkiTemplate._bindings;
  if (!bindings) {
    bindings = new WeakMap();
    window.AnkiTemplate._bindings = bindings;
  }
  window.AnkiTemplate.bindOnce = function (element, eventName, key, handler, options) {
    if (!element || typeof handler !== "function") return;
    var elementBindings = bindings.get(element);
    if (!elementBindings) {
      elementBindings = new Set();
      bindings.set(element, elementBindings);
    }
    var bindingKey = eventName + ":" + key;
    if (elementBindings.has(bindingKey)) return;
    elementBindings.add(bindingKey);
    element.addEventListener(eventName, handler, options);
  };
})();
"""
FIELD_LIST_RENDERER_JS = r"""
(function () {
  function splitFieldValue(value, separator) {
    var input = String(value);
    if (!separator) {
      var single = input.trim();
      return single ? [single] : [];
    }

    var items = [];
    var current = "";
    var index = 0;
    while (index < input.length) {
      if (input.charAt(index) === "\\") {
        if (input.slice(index + 1, index + 1 + separator.length) === separator) {
          current += separator;
          index += separator.length + 1;
        } else if (input.charAt(index + 1) === "\\") {
          current += "\\";
          index += 2;
        } else {
          current += "\\";
          index += 1;
        }
      } else if (input.slice(index, index + separator.length) === separator) {
        items.push(current.trim());
        current = "";
        index += separator.length;
      } else {
        current += input.charAt(index);
        index += 1;
      }
    }
    items.push(current.trim());
    return items.filter(function (item) { return item.length > 0; });
  }

  function warn(message) {
    if (window.console && typeof window.console.warn === "function") {
      window.console.warn(message);
    }
  }

  function renderFieldLists(root) {
    root.querySelectorAll("[data-anki-list]").forEach(function (container) {
      if (container.getAttribute("data-anki-list-processed") !== "true") {
        var itemMode = container.getAttribute("data-item-mode") || "text";
        if (itemMode !== "text" && itemMode !== "html") {
          warn("Unknown data-item-mode; rendering list items as text.");
          itemMode = "text";
        }

        var separator = container.getAttribute("data-separator");
        if (separator === null) separator = "|";
        if (separator === "") warn("Empty data-separator treats the field as one item.");
        var source = itemMode === "html" ? container.innerHTML : container.textContent;
        var items = splitFieldValue(source, separator);
        var displayMode = container.getAttribute("data-display-mode");
        var legacyOverflow = container.getAttribute("data-overflow") || "all";
        if (displayMode === null) {
          displayMode = legacyOverflow === "hide" ? "limit" : legacyOverflow;
        }
        if (["all", "limit", "expand", "step"].indexOf(displayMode) === -1) {
          warn("Unknown list display mode; showing all list items.");
          displayMode = "all";
        }

        var countText = container.getAttribute("data-display-count");
        if (countText === null) countText = container.getAttribute("data-max-items");
        var displayCount = Number(countText);
        if ((displayMode === "limit" || displayMode === "expand") &&
            (!/^[1-9][0-9]*$/.test(countText || "") || !isFinite(displayCount))) {
          warn("A positive display count is required for limit and expand; showing all list items.");
          displayMode = "all";
        }

        var itemStyle = container.getAttribute("data-item-style") || "default";
        if (!/^[A-Za-z0-9_-]+$/.test(itemStyle)) {
          warn("Invalid data-item-style; using the default item style.");
          itemStyle = "default";
        }

        var list = document.createElement("ul");
        list.className = "anki-field-list__items";
        var visibleCount = displayMode === "all" || displayMode === "step"
          ? items.length
          : Math.min(displayCount, items.length);
        var itemCount = displayMode === "limit" ? visibleCount : items.length;
        for (var index = 0; index < itemCount; index += 1) {
          var item = document.createElement("li");
          item.className = "anki-field-list__item anki-field-list__item--" + itemStyle;
          if (itemMode === "html") {
            item.innerHTML = items[index];
          } else {
            item.textContent = items[index];
          }
          item.hidden = (displayMode === "expand" && index >= visibleCount) ||
            (displayMode === "step" && index !== 0);
          list.appendChild(item);
        }

        while (container.firstChild) container.removeChild(container.firstChild);
        container.appendChild(list);
        if (displayMode === "expand" && items.length > visibleCount) {
          var button = document.createElement("button");
          button.type = "button";
          button.className = "anki-field-list__toggle";
          button.setAttribute("data-anki-list-toggle", "");
          button.setAttribute("aria-expanded", "false");
          button.setAttribute("aria-label", "Show all list items");
          button.textContent = "Show more";
          container.appendChild(button);
        }
        if (displayMode === "step") {
          container.setAttribute("data-step-index", items.length ? "0" : "-1");
          var navigation = document.createElement("div");
          navigation.className = "anki-field-list__step-navigation";
          navigation.setAttribute("data-anki-list-step-navigation", "");

          var previous = document.createElement("button");
          previous.type = "button";
          previous.className = "anki-field-list__step-button anki-field-list__step-button--previous";
          previous.setAttribute("data-anki-list-step-previous", "");
          previous.setAttribute(
            "aria-label",
            "Previous " + (container.getAttribute("data-item-label") || "item").toLowerCase()
          );
          previous.textContent = "Previous";
          navigation.appendChild(previous);

          var position = document.createElement("span");
          position.className = "anki-field-list__step-position";
          position.setAttribute("data-anki-list-step-position", "");
          position.setAttribute("role", "status");
          position.setAttribute("aria-live", "polite");
          navigation.appendChild(position);

          var next = document.createElement("button");
          next.type = "button";
          next.className = "anki-field-list__step-button anki-field-list__step-button--next";
          next.setAttribute("data-anki-list-step-next", "");
          next.setAttribute(
            "aria-label",
            "Next " + (container.getAttribute("data-item-label") || "item").toLowerCase()
          );
          next.textContent = "Next";
          navigation.appendChild(next);
          container.appendChild(navigation);
        }
        container.setAttribute("data-anki-list-processed", "true");
      }

      var toggle = container.querySelector("[data-anki-list-toggle]");
      if (toggle) {
        var renderedList = container.querySelector(".anki-field-list__items");
        var hiddenAfterText = container.getAttribute("data-display-count");
        if (hiddenAfterText === null) hiddenAfterText = container.getAttribute("data-max-items");
        var hiddenAfter = Number(hiddenAfterText);
        window.AnkiTemplate.bindOnce(
          toggle,
          "click",
          "anki-field-list-toggle",
          function () {
            var expanded = toggle.getAttribute("aria-expanded") === "true";
            Array.prototype.forEach.call(renderedList.children, function (item, index) {
              if (index >= hiddenAfter) item.hidden = expanded;
            });
            toggle.setAttribute("aria-expanded", String(!expanded));
            toggle.textContent = expanded ? "Show more" : "Show less";
            toggle.setAttribute("aria-label", expanded ? "Show all list items" : "Show fewer list items");
          }
        );
      }

      var navigation = container.querySelector("[data-anki-list-step-navigation]");
      if (navigation) {
        var stepItems = container.querySelector(".anki-field-list__items").children;
        var previousButton = navigation.querySelector("[data-anki-list-step-previous]");
        var nextButton = navigation.querySelector("[data-anki-list-step-next]");
        var position = navigation.querySelector("[data-anki-list-step-position]");
        function updateStep(nextIndex) {
          var current = stepItems.length
            ? Math.max(0, Math.min(stepItems.length - 1, nextIndex))
            : -1;
          container.setAttribute("data-step-index", String(current));
          Array.prototype.forEach.call(stepItems, function (item, index) {
            item.hidden = index !== current;
          });
          previousButton.disabled = current <= 0;
          nextButton.disabled = current < 0 || current >= stepItems.length - 1;
          previousButton.setAttribute("aria-disabled", String(previousButton.disabled));
          nextButton.setAttribute("aria-disabled", String(nextButton.disabled));
          var itemLabel = container.getAttribute("data-item-label") || "Item";
          position.textContent = current < 0
            ? "0 / 0"
            : itemLabel + " " + (current + 1) + " / " + stepItems.length;
        }
        updateStep(Number(container.getAttribute("data-step-index")) || 0);
        window.AnkiTemplate.bindOnce(
          previousButton,
          "click",
          "anki-field-list-step-previous",
          function () {
            updateStep(Number(container.getAttribute("data-step-index")) - 1);
          }
        );
        window.AnkiTemplate.bindOnce(
          nextButton,
          "click",
          "anki-field-list-step-next",
          function () {
            updateStep(Number(container.getAttribute("data-step-index")) + 1);
          }
        );
        window.AnkiTemplate.bindOnce(
          navigation,
          "keydown",
          "anki-field-list-step-keyboard",
          function (event) {
            if (event.key === "ArrowLeft") {
              event.preventDefault();
              updateStep(Number(container.getAttribute("data-step-index")) - 1);
            } else if (event.key === "ArrowRight") {
              event.preventDefault();
              updateStep(Number(container.getAttribute("data-step-index")) + 1);
            }
          }
        );
      }
    });
  }

  window.AnkiTemplate.splitFieldValue = splitFieldValue;
  window.AnkiTemplate.renderFieldLists = renderFieldLists;
  renderFieldLists(document);
})();
"""
COMPONENT_EDITORIAL_CSS = """.anki-component-card {
  box-sizing: border-box;
  width: min(100%, 54rem);
  min-height: 68vh;
  margin: 0 auto;
  padding: clamp(1.25rem, 5vw, 3.75rem);
  color: #202b33;
  background: #f6f4ef;
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
  font-size: clamp(1rem, 2.4vw, 1.2rem);
  line-height: 1.65;
  text-align: left;
}
.anki-component-card--front {
  display: flex;
  flex-direction: column;
  justify-content: center;
  min-height: 72vh;
}
.anki-component--term h1 {
  max-width: 15ch;
  margin: 0;
  color: #18272f;
  font-size: clamp(2.8rem, 8vw, 5.25rem);
  font-weight: 680;
  letter-spacing: -0.055em;
  line-height: 1.02;
  overflow-wrap: anywhere;
}
.anki-component__eyebrow {
  margin: 0 0 0.6rem;
  color: #728087;
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.13em;
  line-height: 1.4;
  text-transform: uppercase;
}
.anki-component__title {
  margin: 0;
  color: #25353c;
  font-size: clamp(1.25rem, 3vw, 1.65rem);
  font-weight: 620;
  letter-spacing: -0.025em;
  line-height: 1.25;
}
.anki-component--definition-list,
.anki-component--example-list,
.anki-component--mnemonic {
  margin: 0 0 1.25rem;
  padding: clamp(1rem, 3vw, 1.75rem);
  border: 1px solid #e1e5e2;
  border-radius: 1rem;
  background: #fff;
  box-shadow: 0 8px 24px rgba(27, 44, 49, 0.035);
}
.anki-component__list {
  margin-top: 0.85rem;
}
.anki-field-list__items {
  display: grid;
  gap: 0.65rem;
  margin: 0;
  padding: 0;
  list-style: none;
}
.anki-field-list__item {
  min-width: 0;
  overflow-wrap: anywhere;
}
.anki-field-list__item--definition {
  padding: 0.85rem 1rem;
  border-left: 3px solid #587b70;
  border-radius: 0.25rem 0.65rem 0.65rem 0.25rem;
  background: #f2f6f3;
}
.anki-field-list__item--example {
  padding: 0.8rem 1rem;
  border-radius: 0.65rem;
  background: #f6f5f1;
  color: #46575c;
}
.anki-field-list__item--mnemonic {
  padding: 0.8rem 1rem;
  border: 1px dashed #b5a16e;
  border-radius: 0.65rem;
  background: #fbf8ef;
  color: #574d35;
}
.anki-field-list__toggle {
  margin-top: 0.85rem;
  padding: 0.45rem 0.75rem;
  border: 1px solid #cad4d0;
  border-radius: 999px;
  background: transparent;
  color: #425f57;
  font: inherit;
  font-size: 0.82rem;
  cursor: pointer;
}
.anki-field-list__step-navigation {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  margin-top: 0.85rem;
}
.anki-field-list__step-button {
  padding: 0.45rem 0.75rem;
  border: 1px solid #cad4d0;
  border-radius: 999px;
  background: transparent;
  color: #425f57;
  font: inherit;
  font-size: 0.82rem;
  cursor: pointer;
}
.anki-field-list__step-button:disabled {
  opacity: 0.45;
  cursor: default;
}
.anki-field-list__step-position {
  color: #728087;
  font-size: 0.82rem;
  font-variant-numeric: tabular-nums;
}
#answer {
  height: 1px;
  margin: 2rem auto;
  border: 0;
  background: #dce1df;
}
@media (max-width: 480px) {
  .anki-component-card {
    min-height: 58vh;
    padding: 1rem;
  }
  .anki-component-card--front { min-height: 62vh; }
}
.nightMode .anki-component-card {
  color: #e7ecec;
  background: #1d272c;
}
.nightMode .anki-component--term h1,
.nightMode .anki-component__title { color: #f1f3f1; }
.nightMode .anki-component--definition-list,
.nightMode .anki-component--example-list,
.nightMode .anki-component--mnemonic {
  border-color: #354146;
  background: #263237;
  box-shadow: none;
}
.nightMode .anki-field-list__item--definition {
  border-left-color: #91b6a8;
  background: #2d403d;
}
.nightMode .anki-field-list__item--example {
  background: #303a3d;
  color: #d6dfdd;
}
.nightMode .anki-field-list__item--mnemonic {
  border-color: #8d805b;
  background: #39362b;
  color: #e4d7b1;
}
.nightMode .anki-field-list__toggle {
  border-color: #53625f;
  color: #c4d9d1;
}
.nightMode .anki-field-list__step-button {
  border-color: #53625f;
  color: #c4d9d1;
}
.nightMode .anki-field-list__step-position { color: #a9b8b7; }
"""


def must_mapping(value, name):
    if not isinstance(value, dict):
        raise ValueError("'{}' must be a JSON object".format(name))


def must_string(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("'{}' must be a non-empty string".format(name))


def validate_note_id(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("'{}' must be a non-empty string".format(NOTE_ID_FIELD))
    if len(value) > MAX_NOTE_ID_LENGTH:
        raise ValueError("'{}' must be at most {} Unicode code points".format(
            NOTE_ID_FIELD, MAX_NOTE_ID_LENGTH
        ))
    if any(unicodedata.category(char) in ("Cc", "Cs") for char in value):
        raise ValueError("'{}' must not contain control characters or unpaired surrogates".format(
            NOTE_ID_FIELD
        ))
    return True


def validate_config(config):
    must_mapping(config, "config")
    if config.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("'schema_version' must be {}".format(SCHEMA_VERSION))
    model_key = config.get("model_key")
    if not isinstance(model_key, str) or not MODEL_KEY_RE.fullmatch(model_key):
        raise ValueError("'model_key' must use lowercase ASCII kebab-case")
    must_string(config.get("model_name"), "model_name")
    note_type = config.get("note_type")
    if note_type not in ("basic", "basic_reversed", "cloze"):
        raise ValueError("'note_type' must be basic, basic_reversed, or cloze")
    fields = config.get("fields")
    if not isinstance(fields, list) or not fields:
        raise ValueError("'fields' must be a non-empty array")

    names = set()
    cloze_fields = []
    visible_sides = set()
    for index, field in enumerate(fields):
        label = "fields[{}]".format(index)
        must_mapping(field, label)
        name = field.get("name")
        must_string(name, label + ".name")
        if not FIELD_NAME_RE.fullmatch(name):
            raise ValueError("'{}.name' must contain only letters, digits, and underscores, and start with a letter".format(label))
        if name in names:
            raise ValueError("Duplicate field name '{}'".format(name))
        names.add(name)
        field_type = field.get("type")
        if field_type not in FIELD_TYPES:
            raise ValueError("Unsupported type '{}' for '{}'".format(field_type, name))
        if "role" in field and (
            not isinstance(field["role"], str) or field["role"] not in FIELD_ROLES
        ):
            raise ValueError("'{}.role' must be one of the supported field roles".format(label))
        if "content_format" in field:
            if note_type == "cloze":
                raise ValueError("'{}.content_format' is not supported with note_type 'cloze'".format(label))
            if (
                not isinstance(field["content_format"], str)
                or field["content_format"] not in CONTENT_FORMATS
            ):
                raise ValueError("'{}.content_format' must be 'json'".format(label))
            if field_type != "text":
                raise ValueError("'{}.content_format' is only supported for type 'text'".format(label))
        if not isinstance(field.get("required", False), bool):
            raise ValueError("'{}.required' must be true or false".format(label))
        side = field.get("side", "both" if field_type == "cloze" else "back")
        if side not in SIDES:
            raise ValueError("'{}.side' must be front, back, or both".format(label))
        if field_type == "cloze":
            cloze_fields.append(field)
        else:
            visible_sides.update(("front", "back") if side == "both" else (side,))
        if "lang" in field:
            must_string(field["lang"], label + ".lang")
            if any(char in field["lang"] for char in '"<>'):
                raise ValueError("'{}.lang' must be a language tag".format(label))

    if note_type == "cloze":
        if len(cloze_fields) != 1:
            raise ValueError("A cloze note type requires exactly one field with type 'cloze'")
    elif cloze_fields:
        raise ValueError("Fields with type 'cloze' can only be used with note_type 'cloze'")
    elif not {"front", "back"}.issubset(visible_sides):
        raise ValueError("Basic note types need at least one field on both front and back")
    return True


def validate_custom_html(config, template_name, template, field_names):
    errors = []
    warnings = []
    stack = []
    token_starts = set()
    token_closings = set()
    declared_fields = set(field_names)
    folded_fields = {}
    for name in field_names:
        folded_fields.setdefault(name.casefold(), []).append(name)

    def line_at(position):
        return template.count("\n", 0, position) + 1

    def issue(message, position, warning=False):
        target = warnings if warning else errors
        target.append("{}:{}: {}".format(template_name, line_at(position), message))

    def resolve_field(name, position):
        if name in declared_fields or name in CUSTOM_HTML_SPECIAL_FIELDS:
            if name == "FrontSide" and template_name == "front.html":
                issue("FrontSide is only allowed in back.html", position)
            return
        case_matches = folded_fields.get(name.casefold(), [])
        if case_matches:
            issue(
                "field {!r} has incorrect case; use {!r}".format(name, case_matches[0]),
                position,
            )
        else:
            issue("unknown field {!r}".format(name), position)

    for match in CUSTOM_HTML_TOKEN_RE.finditer(template):
        token_starts.add(match.start())
        token_closings.add(match.end() - 2)
        expression = match.group(1).strip()
        if not expression:
            issue("empty Anki template expression", match.start(), warning=True)
            continue

        if expression.startswith(("#", "^")):
            field_name = expression[1:].strip()
            if not field_name:
                issue("conditional block has no field name", match.start())
            else:
                resolve_field(field_name, match.start())
                stack.append((field_name, match.start()))
            continue

        if expression.startswith("/"):
            field_name = expression[1:].strip()
            if not field_name:
                issue("conditional closing block has no field name", match.start())
            elif not stack:
                issue("unexpected closing block for {!r}".format(field_name), match.start())
            elif stack[-1][0] != field_name:
                issue(
                    "closing block for {!r} does not match open block for {!r}".format(
                        field_name, stack[-1][0]
                    ),
                    match.start(),
                )
            else:
                stack.pop()
            continue

        if expression in CUSTOM_HTML_SPECIAL_FIELDS:
            resolve_field(expression, match.start())
            continue
        if expression in declared_fields:
            continue

        tts_match = CUSTOM_HTML_TTS_RE.fullmatch(expression)
        if tts_match:
            resolve_field(tts_match.group(1).strip(), match.start())
            continue

        if ":" in expression:
            filters, field_name = expression.rsplit(":", 1)
            filter_names = [name.strip() for name in filters.split(":")]
            if all(name in CUSTOM_HTML_FILTERS for name in filter_names):
                resolve_field(field_name.strip(), match.start())
            else:
                issue(
                    "unrecognized Anki template syntax {!r}".format(expression),
                    match.start(),
                    warning=True,
                )
            continue

        if re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_ -]*", expression):
            resolve_field(expression, match.start())
        else:
            issue(
                "unrecognized Anki template syntax {!r}".format(expression),
                match.start(),
                warning=True,
            )

    for opening in re.finditer(r"\{\{", template):
        if opening.start() not in token_starts:
            issue("unclosed Anki template expression", opening.start(), warning=True)
    for closing in re.finditer(r"\}\}", template):
        if closing.start() not in token_closings:
            issue("unmatched Anki template closing braces", closing.start(), warning=True)

    for field_name, position in stack:
        issue("unclosed conditional block for {!r}".format(field_name), position)

    if errors:
        raise ValueError("; ".join(errors))
    return warnings


def _read_custom_template_resource(config_path, resource_name):
    resource = config_path.parent / resource_name
    if not resource.is_file():
        raise ValueError("Template resource not found: {}".format(resource))
    try:
        return resource.read_bytes().decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("Template resource is not valid UTF-8: {}".format(resource)) from error


def validate_custom_html_config(config, config_path):
    must_mapping(config, "config")
    if config.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("'schema_version' must be {}".format(SCHEMA_VERSION))
    if config.get("mode") != "custom_html":
        raise ValueError("'mode' must be 'custom_html'")
    must_string(config.get("name"), "name")
    if config["name"] in (".", "..") or any(
        separator in config["name"] for separator in ("/", "\\")
    ):
        raise ValueError("'name' must be a single directory name")

    fields = config.get("fields")
    if not isinstance(fields, list) or not fields:
        raise ValueError("'fields' must be a non-empty array")
    field_names = []
    for index, field in enumerate(fields):
        label = "fields[{}]".format(index)
        must_mapping(field, label)
        name = field.get("name")
        must_string(name, label + ".name")
        if any(char in name for char in "{}<>") or any(
            ord(char) < 32 for char in name
        ):
            raise ValueError("'{}.name' contains unsupported characters".format(label))
        if name in field_names:
            raise ValueError("Duplicate field name {!r}".format(name))
        field_names.append(name)
        content_hint = field.get("content_hint", "text")
        if content_hint not in ("text", "audio_markup", "image_markup", "html"):
            raise ValueError(
                "'{}.content_hint' must be text, audio_markup, image_markup, or html".format(
                    label
                )
            )

    resources = {}
    for key in ("front_template", "back_template", "styling", "javascript"):
        if key == "javascript" and (key not in config or config[key] is None):
            continue
        resource_name = config.get(key)
        must_string(resource_name, key)
        resource_path = Path(resource_name)
        if resource_path.is_absolute():
            raise ValueError("'{}' must be relative to template.json".format(key))
        resources[key] = _read_custom_template_resource(
            config_path, resource_path
        )
    return field_names, resources


def _inline_javascript(template, javascript, include_field_list_renderer=False):
    runtime = FIELD_LIST_RENDERER_JS if include_field_list_renderer else ""
    user_javascript = javascript if javascript and javascript.strip() else ""
    if not runtime and not user_javascript:
        return template

    safe_javascript = re.sub(
        r"</script", r"<\\/script", user_javascript, flags=re.IGNORECASE
    )
    script_source = (
        ANKI_TEMPLATE_JS_BOOTSTRAP
        + runtime
        + "(function () {\n" + safe_javascript + "\n}).call(window);\n"
    )
    script = """<script>
(function (script) {
  if (!script || script.getAttribute("data-atg-initialized") === "true") return;
  script.setAttribute("data-atg-initialized", "true");

""" + script_source + """
})(document.currentScript);
</script>
"""
    body_match = list(re.finditer(r"</body\s*>", template, flags=re.IGNORECASE))
    html_match = list(re.finditer(r"</html\s*>", template, flags=re.IGNORECASE))
    insertion = body_match[-1] if body_match else html_match[-1] if html_match else None
    if insertion:
        return template[:insertion.start()] + script + template[insertion.start():]
    return template + ("\n" if template and not template.endswith("\n") else "") + script


def generate_custom_html(config, config_path, output_root):
    field_names, resources = validate_custom_html_config(config, config_path)
    front_template = resources["front_template"]
    back_template = resources["back_template"]
    front_has_lists = bool(
        re.search(r"\bdata-anki-list(?:\s|=|>)", front_template, re.IGNORECASE)
    )
    back_has_lists = bool(
        re.search(r"\bdata-anki-list(?:\s|=|>)", back_template, re.IGNORECASE)
    )
    back_uses_frontside = bool(
        re.search(r"\{\{\s*FrontSide\s*\}\}", back_template)
    )
    warnings = []
    for key, filename in (
        ("front_template", "front.html"),
        ("back_template", "back.html"),
    ):
        warnings.extend(
            validate_custom_html(config, filename, resources[key], field_names)
        )
    for warning in warnings:
        print("Warning: {}".format(warning), file=sys.stderr)

    javascript = resources.get("javascript")
    front = _inline_javascript(
        front_template, javascript, include_field_list_renderer=front_has_lists
    )
    back = _inline_javascript(
        back_template,
        javascript,
        include_field_list_renderer=back_has_lists
        or (back_uses_frontside and front_has_lists),
    )
    output_dir = output_root / config["name"]
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "front.html").write_text(front, encoding="utf-8", newline="")
    (output_dir / "back.html").write_text(back, encoding="utf-8", newline="")
    (output_dir / "styling.css").write_text(
        resources["styling"], encoding="utf-8", newline=""
    )
    if "javascript" in resources:
        (output_dir / "javascript.js").write_text(
            resources["javascript"], encoding="utf-8", newline=""
        )

    lines = [
        "Anki Template: {}".format(config["name"]),
        "",
        "1. Create a note type in Anki and add these fields in this order:",
    ]
    lines.extend("- {}".format(name) for name in field_names)
    lines.extend(
        [
            "",
            "2. Open the note type's card template editor.",
            "3. Copy front.html into Front Template.",
            "4. Copy back.html into Back Template.",
            "5. Copy styling.css into Styling.",
            "6. Import your own TSV separately; this generator does not create or import card content.",
        ]
    )
    if "javascript" in resources and resources["javascript"].strip():
        lines.extend(
            [
                "",
                "JavaScript is already embedded in front.html and back.html. "
                "javascript.js is retained as the editable source.",
                "For repeat-safe event binding, use "
                "window.AnkiTemplate.bindOnce(element, eventName, key, handler, options).",
            ]
        )
    (output_dir / "INSTALL.txt").write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline=""
    )
    return output_dir


def validate_component_config(config):
    must_mapping(config, "config")
    if config.get("mode") not in (None, "component"):
        raise ValueError("'mode' must be 'component' when provided")
    if "schema_version" in config and config["schema_version"] != SCHEMA_VERSION:
        raise ValueError("'schema_version' must be {}".format(SCHEMA_VERSION))
    allowed_config_keys = {
        "mode", "schema_version", "name", "theme", "front", "back", "fields"
    }
    unknown_keys = sorted(set(config) - allowed_config_keys)
    if unknown_keys:
        raise ValueError("Unsupported component config key(s): {}".format(", ".join(unknown_keys)))
    if "fields" in config:
        raise ValueError("'fields' is inferred from component field references")

    name = config.get("name")
    must_string(name, "name")
    if name in (".", "..") or any(
        separator in name for separator in ("/", "\\")
    ) or any(ord(char) < 32 for char in name):
        raise ValueError("'name' must be a single directory name")
    theme = config.get("theme", "editorial")
    if theme != "editorial":
        raise ValueError("'theme' must be 'editorial'")

    field_names = []
    normalized_sides = {}
    for side in ("front", "back"):
        components = config.get(side)
        if not isinstance(components, list):
            raise ValueError("'{}' must be an array of components".format(side))
        normalized = []
        for index, component in enumerate(components):
            label = "{}[{}]".format(side, index)
            must_mapping(component, label)
            component_type = component.get("type")
            if not isinstance(component_type, str) or component_type not in COMPONENT_TYPES:
                raise ValueError(
                    "'{}.type' must be one of: {}".format(
                        label, ", ".join(sorted(COMPONENT_TYPES))
                    )
                )
            field_name = component.get("field")
            must_string(field_name, label + ".field")
            if any(char in field_name for char in "{}<>") or any(
                ord(char) < 32 for char in field_name
            ):
                raise ValueError("'{}.field' contains unsupported characters".format(label))
            if field_name not in field_names:
                field_names.append(field_name)

            allowed_component_keys = {"type", "field"}
            normalized_component = dict(component)
            if component_type in COMPONENT_LIST_TYPES:
                allowed_component_keys.update(
                    {"separator", "limit", "overflow", "display", "item_mode", "label"}
                )
                separator = component.get("separator", "|")
                if not isinstance(separator, str) or separator == "":
                    raise ValueError("'{}.separator' must be a non-empty string".format(label))
                if "display" in component:
                    if "limit" in component or "overflow" in component:
                        raise ValueError(
                            "'{}.display' cannot be combined with legacy 'limit' or 'overflow'".format(label)
                        )
                    display = component["display"]
                    must_mapping(display, label + ".display")
                    unknown_display_keys = sorted(set(display) - {"mode", "count"})
                    if unknown_display_keys:
                        raise ValueError(
                            "Unsupported option(s) in {}.display: {}".format(
                                label, ", ".join(unknown_display_keys)
                            )
                        )
                    display_mode = display.get("mode")
                    if display_mode not in ("all", "limit", "expand", "step"):
                        raise ValueError(
                            "'{}.display.mode' must be 'all', 'limit', 'expand', or 'step'".format(label)
                        )
                    display_count = display.get("count")
                    if display_mode in ("limit", "expand"):
                        if (
                            not isinstance(display_count, int)
                            or isinstance(display_count, bool)
                            or display_count < 1
                        ):
                            raise ValueError(
                                "'{}.display.count' must be a positive integer for mode '{}'".format(
                                    label, display_mode
                                )
                            )
                    elif "count" in display:
                        raise ValueError(
                            "'{}.display.count' is only valid for 'limit' and 'expand'".format(label)
                        )
                    legacy_overflow = {
                        "all": "all", "limit": "hide", "expand": "expand", "step": "all"
                    }[display_mode]
                else:
                    limit = component.get("limit", "all")
                    if limit != "all" and (
                        not isinstance(limit, int) or isinstance(limit, bool) or limit < 1
                    ):
                        raise ValueError("'{}.limit' must be a positive integer or 'all'".format(label))
                    legacy_overflow = component.get(
                        "overflow", "all" if limit == "all" else "hide"
                    )
                    allowed_overflows = ("all",) if limit == "all" else ("hide", "expand")
                    if legacy_overflow not in allowed_overflows:
                        raise ValueError(
                            "'{}.overflow' must be one of: {}".format(
                                label, ", ".join(allowed_overflows)
                            )
                        )
                    display_mode = (
                        "limit" if legacy_overflow == "hide" else legacy_overflow
                    )
                    display_count = limit if limit != "all" else None
                item_mode = component.get("item_mode", "text")
                if item_mode not in ("text", "html"):
                    raise ValueError("'{}.item_mode' must be 'text' or 'html'".format(label))
                normalized_component.update(
                    {
                        "separator": separator,
                        "display_mode": display_mode,
                        "display_count": display_count,
                        "legacy_overflow": legacy_overflow,
                        "item_mode": item_mode,
                    }
                )
                if "label" in component:
                    must_string(component["label"], label + ".label")

            unknown_component_keys = sorted(set(component) - allowed_component_keys)
            if unknown_component_keys:
                raise ValueError(
                    "Unsupported option(s) in {}: {}".format(
                        label, ", ".join(unknown_component_keys)
                    )
                )
            normalized.append(normalized_component)
        normalized_sides[side] = normalized

    if not field_names:
        raise ValueError("At least one component is required")
    return field_names, normalized_sides["front"], normalized_sides["back"]


def _component_field_guard(field_name, markup):
    return "{{#" + field_name + "}}" + markup + "{{/" + field_name + "}}"


def _repeatable_component_markup(component, style):
    field_name = component["field"]
    display_count = component["display_count"]
    item_labels = {
        "definition": "Definition",
        "example": "Example",
        "mnemonic": "Mnemonic",
    }
    attributes = [
        'class="anki-field-list anki-component__list"',
        "data-anki-list",
        'data-separator="{}"'.format(html.escape(component["separator"], quote=True)),
        'data-display-mode="{}"'.format(component["display_mode"]),
        'data-overflow="{}"'.format(component["legacy_overflow"]),
        'data-item-style="{}"'.format(style),
        'data-item-mode="{}"'.format(component["item_mode"]),
        'data-item-label="{}"'.format(item_labels[style]),
    ]
    if display_count is not None:
        attributes.append('data-display-count="{}"'.format(display_count))
        attributes.append('data-max-items="{}"'.format(display_count))
    return '<div ' + " ".join(attributes) + '>{{' + field_name + '}}</div>'


def render_term_component(component):
    field_name = component["field"]
    markup = (
        '<header class="anki-component anki-component--term">'
        '<p class="anki-component__eyebrow">TERM</p>'
        '<h1>{{' + field_name + "}}</h1></header>"
    )
    return _component_field_guard(field_name, markup)


def render_definition_list_component(component):
    label = html.escape(component.get("label", "Definitions"))
    content = (
        '<section class="anki-component anki-component--definition-list">'
        '<p class="anki-component__eyebrow">CORE</p>'
        '<h2 class="anki-component__title">{}</h2>'.format(label)
        + _repeatable_component_markup(component, "definition")
        + "</section>"
    )
    return _component_field_guard(component["field"], content)


def render_example_list_component(component):
    label = html.escape(component.get("label", "Examples"))
    content = (
        '<section class="anki-component anki-component--example-list">'
        '<p class="anki-component__eyebrow">IN CONTEXT</p>'
        '<h2 class="anki-component__title">{}</h2>'.format(label)
        + _repeatable_component_markup(component, "example")
        + "</section>"
    )
    return _component_field_guard(component["field"], content)


def render_mnemonic_component(component):
    label = html.escape(component.get("label", "Mnemonics"))
    content = (
        '<aside class="anki-component anki-component--mnemonic">'
        '<p class="anki-component__eyebrow">MEMORY</p>'
        '<h2 class="anki-component__title">{}</h2>'.format(label)
        + _repeatable_component_markup(component, "mnemonic")
        + "</aside>"
    )
    return _component_field_guard(component["field"], content)


COMPONENT_RENDERERS = {
    "term": render_term_component,
    "definition_list": render_definition_list_component,
    "example_list": render_example_list_component,
    "mnemonic": render_mnemonic_component,
}


def generate_component_template(config, output_root):
    field_names, front_components, back_components = validate_component_config(config)
    front_markup = "\n".join(
        COMPONENT_RENDERERS[component["type"]](component)
        for component in front_components
    )
    back_markup = "\n".join(
        COMPONENT_RENDERERS[component["type"]](component)
        for component in back_components
    )
    front_template = (
        '<main class="anki-component-card anki-component-card--front">\n'
        + front_markup
        + "\n</main>"
    )
    back_template = (
        "{{FrontSide}}<hr id=answer>\n"
        '<main class="anki-component-card anki-component-card--back">\n'
        + back_markup
        + "\n</main>"
    )
    front_has_lists = any(
        component["type"] in COMPONENT_LIST_TYPES for component in front_components
    )
    back_has_lists = any(
        component["type"] in COMPONENT_LIST_TYPES for component in back_components
    )
    front_output = _inline_javascript(
        front_template, None, include_field_list_renderer=front_has_lists
    )
    back_output = _inline_javascript(
        back_template,
        None,
        include_field_list_renderer=back_has_lists
        or (front_has_lists and "{{FrontSide}}" in back_template),
    )

    output_dir = output_root / config["name"]
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "front.html").write_text(front_output, encoding="utf-8", newline="")
    (output_dir / "back.html").write_text(back_output, encoding="utf-8", newline="")
    (output_dir / "styling.css").write_text(
        COMPONENT_EDITORIAL_CSS, encoding="utf-8", newline=""
    )
    if front_has_lists or back_has_lists:
        javascript = ANKI_TEMPLATE_JS_BOOTSTRAP + FIELD_LIST_RENDERER_JS
        (output_dir / "javascript.js").write_text(
            javascript, encoding="utf-8", newline=""
        )

    lines = [
        "Anki Template: {}".format(config["name"]),
        "",
        "Create these Anki fields in this order (inferred from components):",
        "",
    ]
    lines.extend("- {}".format(name) for name in field_names)
    lines.extend(
        [
            "",
            "Install front.html as Front Template, back.html as Back Template, "
            "and styling.css as Styling.",
            "Generated JavaScript is embedded automatically when a component needs it.",
        ]
    )
    (output_dir / "INSTALL.txt").write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline=""
    )
    return output_dir


def parse_cloze_deletions(value):
    numbers = []
    position = 0
    while True:
        start = value.find("{{c", position)
        if start == -1:
            return numbers
        opening = CLOZE_OPEN_RE.match(value, start)
        if opening is None:
            raise ValueError("malformed cloze marker")
        body_start = opening.end()
        end = value.find("}}", body_start)
        nested_open = value.find("{{", body_start, end if end != -1 else len(value))
        if end == -1 or nested_open != -1:
            raise ValueError("unclosed or nested cloze marker")
        body = value[body_start:end]
        answer, separator, hint = body.partition("::")
        if not answer.strip():
            raise ValueError("cloze answer must not be empty")
        if separator and not hint.strip():
            raise ValueError("cloze hint must not be empty when provided")
        numbers.append(int(opening.group(1)))
        position = end + 2


def validate_filename(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("'{}' must be a non-empty media filename".format(name))
    path = Path(value)
    if path.name != value or value in (".", ".."):
        raise ValueError("'{}' must be a filename, not a path".format(name))


def validate_card_data(config, card, media_dir=None):
    must_mapping(card, "card")
    errors = []
    allowed_names = {field["name"] for field in config["fields"]}
    unknown_names = sorted(set(card) - allowed_names - {NOTE_ID_FIELD})
    if unknown_names:
        errors.append("Unknown field(s): {}".format(", ".join(unknown_names)))
    try:
        validate_note_id(card.get(NOTE_ID_FIELD))
    except ValueError as error:
        errors.append(str(error))

    for field in config["fields"]:
        name = field["name"]
        required = field.get("required", False)
        if field.get("content_format") == "json":
            if name not in card:
                if required:
                    errors.append("Missing required field '{}'".format(name))
                continue
            value = card[name]
            if not isinstance(value, list):
                errors.append("'{}' must be an array of non-empty strings".format(name))
            elif not value:
                if required:
                    errors.append("Missing required field '{}'".format(name))
            else:
                for item_index, item in enumerate(value, 1):
                    if not isinstance(item, str) or not item.strip():
                        errors.append("'{}[{}]' must be a non-empty string".format(name, item_index))
            continue

        value = card.get(name)
        if value is None or value == "":
            if required:
                errors.append("Missing required field '{}'".format(name))
            continue
        field_type = field["type"]
        if field_type in ("text", "cloze"):
            if not isinstance(value, str) or not value.strip():
                errors.append("'{}' must be a non-empty string".format(name))
            elif field_type == "cloze":
                try:
                    if not parse_cloze_deletions(value):
                        errors.append("'{}' must contain at least one valid Anki cloze deletion, e.g. {{c1::answer}}".format(name))
                except ValueError as error:
                    errors.append("'{}' has {}".format(name, error))
        elif field_type in ("image", "audio"):
            try:
                validate_filename(value, name)
                if media_dir is not None and not (Path(media_dir) / value).is_file():
                    errors.append("Media file for '{}' not found: {}".format(name, value))
            except ValueError as error:
                errors.append(str(error))
    if errors:
        raise ValueError("; ".join(errors))
    return True


def render_content(items):
    if not items:
        return ""
    rendered_items = "".join(
        '<li class="content-list-item">{}</li>'.format(html.escape(item))
        for item in items
    )
    return '<ul class="content-list">{}</ul>'.format(rendered_items)


def has_json_content_format(config):
    return any(field.get("content_format") == "json" for field in config["fields"])


def prepare_card_data(config, card):
    prepared = dict(card)
    prepared.pop(NOTE_ID_FIELD, None)
    mixed_html = has_json_content_format(config)
    for field in config["fields"]:
        name = field["name"]
        if name not in card:
            continue
        if field.get("content_format") == "json":
            prepared[name] = render_content(card[name])
        elif mixed_html and field["type"] == "text" and isinstance(card[name], str):
            prepared[name] = html.escape(card[name])
    return prepared


def read_card_input(path):
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".jsonl":
        cards = []
        for line_number, line in enumerate(text.splitlines(), 1):
            if not line.strip():
                continue
            try:
                card = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError("line {}: invalid JSON: {}".format(line_number, error))
            cards.append(("line {}".format(line_number), card))
        if not cards:
            raise ValueError("JSONL input contains no cards")
        return cards

    value = json.loads(text)
    if isinstance(value, list):
        return [("card {}".format(index + 1), card) for index, card in enumerate(value)]
    return [("card", value)]


def validate_card_entries(config, entries, media_dir=None):
    record_errors = {}
    identities = {}
    for label, card in entries:
        try:
            validate_card_data(config, card, media_dir)
        except ValueError as error:
            record_errors.setdefault(label, []).append(str(error))

        if isinstance(card, dict):
            try:
                validate_note_id(card.get(NOTE_ID_FIELD))
            except ValueError:
                continue
            identity = (config["model_key"], card[NOTE_ID_FIELD])
            identities.setdefault(identity, []).append(label)

    for (model_key, note_id), labels in identities.items():
        if len(labels) > 1:
            locations = ", ".join(labels)
            message = "Duplicate note identity (model_key={!r}, {}={!r}) in {}".format(
                model_key, NOTE_ID_FIELD, note_id, locations
            )
            for label in labels:
                record_errors.setdefault(label, []).append(message)

    errors = [
        (label, "; ".join(record_errors[label]))
        for label, _ in entries
        if label in record_errors
    ]
    valid_entries = [
        (label, card)
        for label, card in entries
        if label not in record_errors
    ]
    return valid_entries, errors


def validate_card_input(config, path, media_dir=None, report=False, stream=None):
    entries = read_card_input(path)
    valid_entries, record_errors = validate_card_entries(config, entries, media_dir)
    errors = [
        "{}: {}".format(label, message)
        for label, message in record_errors
    ]
    errors_by_label = dict(record_errors)
    output = stream or sys.stdout
    for label, card in entries:
        if report:
            if label in errors_by_label:
                print("{}: INVALID — {}".format(label, errors_by_label[label]), file=output)
            else:
                print("{}: OK".format(label), file=output)
    if report:
        print("{}/{} card(s) valid".format(len(valid_entries), len(entries)), file=output)
        return len(valid_entries), errors
    if errors:
        raise ValueError("; ".join(errors))
    return len(valid_entries)


def export_tsv(config, cards_path, output_path, media_dir=None):
    try:
        import genanki
    except ImportError as error:
        raise ValueError("genanki is required; install it with 'pip install -r requirements.txt'") from error

    entries = read_card_input(cards_path)
    valid_entries, record_errors = validate_card_entries(config, entries, media_dir)
    errors = [
        "{}: {}".format(label, message)
        for label, message in record_errors
    ]
    if errors:
        raise ValueError("; ".join(errors))

    names = [field["name"] for field in config["fields"]]
    cards = [
        (
            prepare_card_data(config, card),
            genanki.guid_for(note_identity_payload(config, card)),
        )
        for _, card in valid_entries
    ]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        handle.write("#separator:Tab\n")
        handle.write("#html:{}\n".format("true" if has_json_content_format(config) else "false"))
        handle.write("#guid column:1\n")
        handle.write("#columns:{}\n".format("\t".join(["GUID"] + names)))
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
        for card, guid in cards:
            writer.writerow([guid] + [card.get(name, "") or "" for name in names])
    return len(cards)


def anki_field(name):
    return "{{" + name + "}}"


def field_markup(field, cloze=False):
    name = field["name"]
    field_type = field["type"]
    lang = ' lang="{}"'.format(field["lang"]) if field.get("lang") else ""
    classes = ["field", "field-" + name]
    component = ROLE_COMPONENTS.get(field.get("role"))
    if component:
        classes.append("component-" + component)
    if field_type == "cloze" or cloze:
        content = "{{cloze:" + name + "}}"
    elif field_type == "image":
        content = '<img class="card-image" src="' + anki_field(name) + '" alt="">'
    elif field_type == "audio":
        content = "[sound:" + anki_field(name) + "]"
    else:
        content = anki_field(name)
    return '{{#' + name + '}}<div class="' + " ".join(classes) + '"' + lang + '>' + content + '</div>{{/' + name + '}}'


def fields_for_side(fields, side, include_both=True):
    result = []
    for field in fields:
        if field["type"] == "cloze":
            continue
        field_side = field.get("side", "back")
        if field_side == side or (include_both and field_side == "both"):
            result.append(field)
    return result


def render_fields(fields, side, include_both=True):
    return "\n".join(field_markup(field) for field in fields_for_side(fields, side, include_both))


def build_templates(config):
    validate_config(config)
    fields = config["fields"]
    note_type = config["note_type"]
    css = """.card {
  box-sizing: border-box;
  min-height: 70vh;
  padding: clamp(1rem, 4vw, 2.5rem);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  font-size: clamp(18px, 4.5vw, 24px);
  line-height: 1.55;
  color: #233;
  background: #f4efe7;
  text-align: center;
}
.field {
  margin: 0.75em auto;
  max-width: 860px;
  overflow-wrap: anywhere;
}
.content-list {
  margin: 0.75em 0;
  padding-left: 1.25em;
  text-align: left;
}
.content-list-item {
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
.content-list-item + .content-list-item {
  margin-top: 0.35em;
}
.field.component-primary {
  font-size: clamp(2rem, 8vw, 3.5rem);
  font-weight: 700;
  line-height: 1.15;
  letter-spacing: -0.02em;
}
.field.component-translation {
  margin-top: 0.4em;
  color: #53656c;
  font-size: clamp(1rem, 3.5vw, 1.25rem);
  line-height: 1.5;
}
.field.component-callout {
  box-sizing: border-box;
  padding: 0.85em 1em;
  border-left: 4px solid #9b6b32;
  border-radius: 0.5rem;
  background: #e9e1d5;
  text-align: left;
}
.card-image {
  max-width: 100%;
  max-height: 65vh;
  object-fit: contain;
  border-radius: 0.5rem;
}
.cloze {
  font-weight: 700;
  color: #9b3a30;
}
hr#answer {
  max-width: 860px;
  margin: 1.25em auto;
  border: 0;
  border-top: 1px solid rgba(35, 51, 51, 0.2);
}
@media (max-width: 480px) {
  .card { padding: 0.75rem; min-height: 60vh; }
}
.nightMode.card {
  color: #e8edf2;
  background: #20252b;
}
.nightMode.card .component-primary { color: #f3f4f6; }
.nightMode.card .component-translation { color: #c4d2df; }
.nightMode.card .component-callout {
  color: #e8edf2;
  border-left-color: #e0ad63;
  background: #2b333b;
}
.nightMode hr#answer { border-top-color: rgba(232, 237, 242, 0.25); }
.nightMode .cloze { color: #ff8c82; }
"""
    if note_type == "cloze":
        cloze_field = next(field for field in fields if field["type"] == "cloze")
        cloze_markup = field_markup(cloze_field, cloze=True)
        front_extra = render_fields(fields, "front")
        back_extra = render_fields(fields, "back")
        front = cloze_markup + ("\n" + front_extra if front_extra else "")
        back = cloze_markup + "<hr id=answer>" + ("\n" + back_extra if back_extra else "")
        return {"front.html": front, "back.html": back, "style.css": css}

    front_fields = render_fields(fields, "front")
    back_fields = render_fields(fields, "back")
    back_only = render_fields(fields, "back", include_both=False)
    front_only = render_fields(fields, "front", include_both=False)
    templates = {
        "front.html": front_fields,
        "back.html": "{{FrontSide}}<hr id=answer>" + back_only,
        "style.css": css,
    }
    if note_type == "basic_reversed":
        templates["reverse_front.html"] = back_fields
        templates["reverse_back.html"] = "{{FrontSide}}<hr id=answer>" + front_only
    return templates


def stable_numeric_id(namespace, value, prefix, mask):
    digest = hashlib.sha256((namespace + "\0" + value).encode("utf-8")).digest()
    return prefix | (int.from_bytes(digest[:8], "big") & mask)


def note_identity_payload(config, card):
    return json.dumps(
        [config["model_key"], card[NOTE_ID_FIELD]],
        ensure_ascii=False,
        separators=(",", ":"),
    )


def export_apkg(config, cards_path, output_path, media_dir=None, deck_name=None):
    try:
        import genanki
    except ImportError as error:
        raise ValueError("genanki is required; install it with 'pip install -r requirements.txt'") from error

    entries = read_card_input(cards_path)
    valid_entries, record_errors = validate_card_entries(config, entries, media_dir)
    errors = [
        "{}: {}".format(label, message)
        for label, message in record_errors
    ]
    if errors:
        raise ValueError("; ".join(errors))
    cards = [
        (card, prepare_card_data(config, card))
        for _, card in valid_entries
    ]

    templates = build_templates(config)
    fields = config["fields"]
    names = [field["name"] for field in fields]
    note_type = config["note_type"]

    resolved_deck_name = deck_name or "Generated Deck"
    model_id = stable_numeric_id("model", config["model_key"], MODEL_ID_PREFIX, MODEL_ID_MASK)
    model_name = config["model_name"]
    css = templates["style.css"]

    if note_type == "cloze":
        model = genanki.Model(
            model_id,
            model_name,
            fields=[{"name": name} for name in names],
            templates=[{"name": "Cloze", "qfmt": templates["front.html"], "afmt": templates["back.html"]}],
            css=css,
            model_type=genanki.Model.CLOZE,
        )
    else:
        model_templates = [{"name": "Card 1", "qfmt": templates["front.html"], "afmt": templates["back.html"]}]
        if note_type == "basic_reversed":
            model_templates.append({"name": "Card 2", "qfmt": templates["reverse_front.html"], "afmt": templates["reverse_back.html"]})
        model = genanki.Model(
            model_id,
            model_name,
            fields=[{"name": name} for name in names],
            templates=model_templates,
            css=css,
        )

    deck_id = stable_numeric_id("deck", resolved_deck_name, DECK_ID_PREFIX, DECK_ID_MASK)
    deck = genanki.Deck(deck_id, resolved_deck_name)
    media_paths = []
    media_dir_path = Path(media_dir) if media_dir is not None else None

    for source_card, card in cards:
        values = [card.get(name, "") or "" for name in names]
        guid = genanki.guid_for(note_identity_payload(config, source_card))
        note = genanki.Note(model=model, fields=values, guid=guid)
        deck.add_note(note)

        if media_dir_path is not None:
            for field in fields:
                if field["type"] in ("image", "audio"):
                    filename = source_card.get(field["name"])
                    if filename:
                        media_paths.append(str(media_dir_path / filename))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    package = genanki.Package(deck)
    package.media_files = list(dict.fromkeys(media_paths))
    package.write_to_file(str(output_path))
    return len(cards)


def main():
    parser = argparse.ArgumentParser(description="Generate and validate JSON-configured Anki card templates")
    subparsers = parser.add_subparsers(dest="command", required=True)
    generate_parser = subparsers.add_parser("generate")
    generate_parser.add_argument("config", type=Path)
    generate_parser.add_argument("--output", type=Path, default=Path("generated"))
    validate_parser = subparsers.add_parser("validate")
    validate_parser.add_argument("config", type=Path)
    validate_parser.add_argument("cards", type=Path)
    validate_parser.add_argument("--media-dir", type=Path, help="also verify referenced media files exist")
    validate_parser.add_argument("--report", action="store_true", help="report each record and continue after invalid cards")
    export_parser = subparsers.add_parser("export-tsv", help="export validated notes as Anki-importable TSV")
    export_parser.add_argument("config", type=Path)
    export_parser.add_argument("cards", type=Path)
    export_parser.add_argument("output", type=Path)
    export_parser.add_argument("--media-dir", type=Path, help="also verify referenced media files exist")
    apkg_parser = subparsers.add_parser("export-apkg", help="export a complete Anki package")
    apkg_parser.add_argument("config", type=Path)
    apkg_parser.add_argument("cards", type=Path)
    apkg_parser.add_argument("output", type=Path)
    apkg_parser.add_argument("--media-dir", type=Path, help="directory containing referenced media files")
    apkg_parser.add_argument("--deck-name", default="Generated Deck", help="name of the Anki deck")
    args = parser.parse_args()

    with args.config.open("r", encoding="utf-8") as handle:
        config = json.load(handle)
    if (
        args.command == "generate"
        and isinstance(config, dict)
        and config.get("mode") == "custom_html"
    ):
        output_dir = generate_custom_html(config, args.config.resolve(), args.output)
        print("Generated templates in", output_dir)
        return
    if (
        args.command == "generate"
        and isinstance(config, dict)
        and (
            config.get("mode") == "component"
            or ("front" in config and "back" in config and "fields" not in config)
        )
    ):
        output_dir = generate_component_template(config, args.output)
        print("Generated component template in", output_dir)
        return
    validate_config(config)
    if args.command == "validate":
        result = validate_card_input(config, args.cards, args.media_dir, report=args.report)
        if args.report:
            valid, errors = result
            if errors:
                raise SystemExit(1)
        else:
            print("{} card(s) valid".format(result))
        return
    if args.command == "export-tsv":
        count = export_tsv(config, args.cards, args.output, args.media_dir)
        print("Exported {} note(s) to {}".format(count, args.output))
        return
    if args.command == "export-apkg":
        count = export_apkg(config, args.cards, args.output, args.media_dir, args.deck_name)
        print("Exported {} note(s) to {}".format(count, args.output))
        return

    args.output.mkdir(parents=True, exist_ok=True)
    templates = build_templates(config)
    for filename, content in templates.items():
        (args.output / filename).write_text(content, encoding="utf-8")
    lines = ["# Anki note fields", "", "Create fields in this order:", ""]
    for field in config["fields"]:
        lines.append("- `{}` — `{}`{}".format(field["name"], field["type"], " (required)" if field.get("required", False) else ""))
    lines.extend(["", "Media files must be added to Anki's collection media folder."])
    (args.output / "FIELDS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Generated templates in", args.output)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, json.JSONDecodeError, OSError) as error:
        print("Error: {}".format(error), file=sys.stderr)
        raise SystemExit(1)
