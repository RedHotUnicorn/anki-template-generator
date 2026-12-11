#!/usr/bin/env python3

import argparse
import html
import json
import re
import sys
from pathlib import Path

SCHEMA_VERSION = 1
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
INTERACTION_RUNTIME_JS = r"""
(function () {
  var api = window.AnkiTemplate = window.AnkiTemplate || {};
  var handlersByElement = api._interactionHandlersByElement;
  if (!handlersByElement) {
    handlersByElement = new WeakMap();
    api._interactionHandlersByElement = handlersByElement;
  }
  var userActionBridges = api._userActionBridges;
  if (!userActionBridges) {
    userActionBridges = Object.create(null);
    api._userActionBridges = userActionBridges;
  }
  var globalActions = api._globalActions;
  if (!globalActions) {
    globalActions = Object.create(null);
    api._globalActions = globalActions;
  }

  api.registerAction = function (element, actionName, handler) {
    if (!element || typeof actionName !== "string" || typeof handler !== "function") return;
    var handlers = handlersByElement.get(element);
    if (!handlers) {
      handlers = Object.create(null);
      handlersByElement.set(element, handlers);
    }
    handlers[actionName] = handler;
  };

  function currentCardRoot() {
    return document.querySelector(".anki-component-card--back") ||
      document.querySelector(".anki-component-card--front") || document;
  }

  function replayAudio() {
    var root = currentCardRoot();
    var target = root.querySelector(".gw-word-audio") ||
      root.querySelector("[data-anki-audio]") ||
      root.querySelector(".replay-button") ||
      document.querySelector(".gw-word-audio") ||
      document.querySelector("[data-anki-audio]") ||
      document.querySelector(".replay-button");
    if (!target) return false;
    if (typeof target.play === "function") {
      target.play();
      return true;
    }
    var replayButton = typeof target.querySelector === "function"
      ? target.querySelector(".replay-button") : null;
    if (replayButton && typeof replayButton.click === "function") {
      replayButton.click();
      return true;
    }
    if (typeof target.click === "function") {
      target.click();
      return true;
    }
    return false;
  }

  function scrollCard(direction) {
    if (typeof window.scrollBy !== "function") return false;
    var amount = Math.max(160, Math.round((window.innerHeight || 600) * 0.7));
    try {
      window.scrollBy({ top: direction * amount, behavior: "smooth" });
    } catch (error) {
      window.scrollBy(0, direction * amount);
    }
    return true;
  }

  globalActions["audio.replay"] = replayAudio;
  globalActions["card.scroll_up"] = function () { return scrollCard(-1); };
  globalActions["card.scroll_down"] = function () { return scrollCard(1); };

  function actionTargets(scope) {
    return Array.prototype.filter.call(
      document.querySelectorAll("[data-anki-action-scope]"),
      function (element) {
        return element.getAttribute("data-anki-action-scope") === scope &&
          handlersByElement.has(element);
      }
    );
  }

  function dispatchAction(actionName) {
    if (typeof actionName !== "string") return false;
    var globalHandler = globalActions[actionName];
    if (globalHandler) return globalHandler() !== false;

    if (actionName.indexOf("custom.") === 0) {
      var customName = actionName.slice("custom.".length);
      var customActions = window.customActions;
      if (!customActions || !Object.prototype.hasOwnProperty.call(customActions, customName) ||
          typeof customActions[customName] !== "function") return false;
      customActions[customName].call(customActions);
      return true;
    }

    var separator = actionName.lastIndexOf(".");
    if (separator <= 0) return false;
    var scope = actionName.slice(0, separator);
    var targets = actionTargets(scope);
    var backRoot = document.querySelector(".anki-component-card--back");
    if (backRoot && targets.length && typeof targets[0].closest === "function") {
      var backTargets = targets.filter(function (element) {
        return element.closest(".anki-component-card--back") === backRoot;
      });
      if (backTargets.length) targets = backTargets;
    }
    for (var index = targets.length - 1; index >= 0; index -= 1) {
      var handlers = handlersByElement.get(targets[index]);
      var handler = handlers && handlers[actionName];
      if (handler) return handler() !== false;
    }
    return false;
  }

  api.dispatchAction = dispatchAction;
  api.getAvailableActions = function () {
    var available = Object.keys(globalActions);
    document.querySelectorAll("[data-anki-action-scope]").forEach(function (element) {
      var handlers = handlersByElement.get(element);
      if (handlers) available = available.concat(Object.keys(handlers));
    });
    return Array.from(new Set(available)).sort();
  };

  function isEditableTarget(target) {
    if (!target) return false;
    if (target.isContentEditable) return true;
    return typeof target.closest === "function" && Boolean(
      target.closest('input, textarea, select, [contenteditable]:not([contenteditable="false"])')
    );
  }

  function keysMatch(binding, event) {
    var pressedKey = event.key || "";
    var configuredKey = binding.key;
    if (pressedKey.length === 1 && configuredKey.length === 1) {
      pressedKey = pressedKey.toLowerCase();
      configuredKey = configuredKey.toLowerCase();
    }
    return pressedKey === configuredKey &&
      Boolean(event.ctrlKey) === binding.ctrl &&
      Boolean(event.altKey) === binding.alt &&
      Boolean(event.shiftKey) === binding.shift;
  }

  api.configureInteractions = function (config) {
    api._interactionConfig = config || { keyboard: [], user_actions: {} };
    var userActions = api._interactionConfig.user_actions || {};
    api._userActionConflicts = [];

    Object.keys(userActionBridges).forEach(function (slot) {
      var name = "userJs" + slot;
      if (window[name] === userActionBridges[slot] && !userActions[slot]) {
        delete window[name];
        delete userActionBridges[slot];
      }
    });
    Object.keys(userActions).forEach(function (slot) {
      var name = "userJs" + slot;
      var current = window[name];
      if (current !== undefined && current !== userActionBridges[slot]) {
        var conflict = name + " is already defined; keeping the existing function/value";
        api._userActionConflicts.push(conflict);
        if (window.console && typeof window.console.warn === "function") {
          window.console.warn(conflict);
        }
        return;
      }
      var actionName = userActions[slot];
      var bridge = function () { return dispatchAction(actionName); };
      userActionBridges[slot] = bridge;
      window[name] = bridge;
    });

    var keyboard = api._interactionConfig.keyboard || [];
    if (keyboard.length && typeof api.bindOnce === "function") {
      api.bindOnce(document, "keydown", "anki-interaction-keyboard", function (event) {
        if (isEditableTarget(event.target)) return;
        var bindings = (api._interactionConfig && api._interactionConfig.keyboard) || [];
        bindings.forEach(function (binding) {
          if (!keysMatch(binding, event)) return;
          var invoked = dispatchAction(binding.action);
          if (invoked && binding.prevent_default && event.cancelable !== false) {
            event.preventDefault();
          }
        });
      });
    }
  };
})();
"""
FIELD_LIST_RENDERER_JS = r"""
(function () {
  function readHtmlTag(input, start) {
    if (input.slice(start, start + 4) === "<!--") {
      var commentEnd = input.indexOf("-->", start + 4);
      if (commentEnd === -1) return null;
      return { raw: input.slice(start, commentEnd + 3) };
    }
    var quote = "";
    var end = start + 1;
    for (; end < input.length; end += 1) {
      var character = input.charAt(end);
      if (quote) {
        if (character === quote) quote = "";
      } else if (character === "\"" || character === "'") {
        quote = character;
      } else if (character === ">") {
        break;
      }
    }
    if (end === input.length) return null;
    var raw = input.slice(start, end + 1);
    var match = raw.match(/^<\s*(\/?)\s*([A-Za-z][A-Za-z0-9:-]*)/);
    if (!match) return { raw: raw };
    return {
      raw: raw,
      name: match[2].toLowerCase(),
      closing: Boolean(match[1]),
      selfClosing: /\/\s*>$/.test(raw)
    };
  }

  function closeHtmlTags(tags) {
    var closing = "";
    for (var index = tags.length - 1; index >= 0; index -= 1) {
      closing += "</" + tags[index].name + ">";
    }
    return closing;
  }

  function splitFieldValue(value, separator, preserveHtmlWrappers) {
    var input = String(value);
    if (!separator) {
      var single = input.trim();
      return single ? [single] : [];
    }

    var items = [];
    var current = "";
    var openHtmlTags = [];
    var voidHtmlTags = {
      area: true, base: true, br: true, col: true, embed: true,
      hr: true, img: true, input: true, link: true, meta: true,
      param: true, source: true, track: true, wbr: true
    };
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
        items.push((current + closeHtmlTags(openHtmlTags)).trim());
        current = preserveHtmlWrappers
          ? openHtmlTags.map(function (tag) { return tag.raw; }).join("")
          : "";
        index += separator.length;
      } else if (preserveHtmlWrappers && input.charAt(index) === "<") {
        var tag = readHtmlTag(input, index);
        if (tag) {
          current += tag.raw;
          if (tag.name && tag.closing) {
            for (var openIndex = openHtmlTags.length - 1; openIndex >= 0; openIndex -= 1) {
              if (openHtmlTags[openIndex].name === tag.name) {
                openHtmlTags.length = openIndex;
                break;
              }
            }
          } else if (tag.name && !tag.selfClosing && !voidHtmlTags[tag.name]) {
            openHtmlTags.push(tag);
          }
          index += tag.raw.length;
        } else {
          current += input.charAt(index);
          index += 1;
        }
      } else {
        current += input.charAt(index);
        index += 1;
      }
    }
    items.push((current + closeHtmlTags(openHtmlTags)).trim());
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
        var items = splitFieldValue(
          source,
          separator,
          itemMode === "html" &&
            container.getAttribute("data-preserve-html-wrappers") === "true"
        );
        var displayMode = container.getAttribute("data-display-mode");
        var legacyOverflow = container.getAttribute("data-overflow") || "all";
        var usesNewDisplayApi = displayMode !== null;
        if (displayMode === null) {
          displayMode = legacyOverflow === "hide" ? "limit" : legacyOverflow;
        }
        if (["all", "limit", "expand", "step"].indexOf(displayMode) === -1) {
          warn("Unknown list display mode; showing all list items.");
          displayMode = "all";
        }

        var displayLimitText = container.getAttribute("data-display-limit");
        var displayCountText = container.getAttribute("data-display-count");
        var legacyCountText = container.getAttribute("data-max-items");
        if (displayLimitText === null && displayMode === "limit") {
          displayLimitText = displayCountText === null ? legacyCountText : displayCountText;
        }
        var initialVisibleText = container.getAttribute("data-initial-visible");
        if (initialVisibleText === null && displayMode === "expand") {
          if (displayCountText !== null) initialVisibleText = displayCountText;
          else if (!usesNewDisplayApi) initialVisibleText = legacyCountText;
          else initialVisibleText = "1";
        }
        var displayLimit = displayLimitText === null ? null : Number(displayLimitText);
        var initialVisible = initialVisibleText === null ? null : Number(initialVisibleText);
        function isPositiveIntegerText(value) {
          return /^[1-9][0-9]*$/.test(value || "") && isFinite(Number(value));
        }
        if (displayMode === "limit" && !isPositiveIntegerText(displayLimitText)) {
          warn("A positive display limit is required for limit mode; showing all list items.");
          displayMode = "all";
        }
        if (displayMode === "expand" && !isPositiveIntegerText(initialVisibleText)) {
          warn("A positive initial visible count is required for expand mode; showing all list items.");
          displayMode = "all";
        }
        if (displayMode === "expand" && displayLimitText !== null &&
            (!isPositiveIntegerText(displayLimitText) || displayLimit < initialVisible)) {
          warn("The display limit must be at least initial_visible; showing all list items.");
          displayMode = "all";
        }

        var itemStyle = container.getAttribute("data-item-style") || "default";
        if (!/^[A-Za-z0-9_-]+$/.test(itemStyle)) {
          warn("Invalid data-item-style; using the default item style.");
          itemStyle = "default";
        }

        var list = document.createElement("ul");
        list.className = "anki-field-list__items";
        var itemCount = items.length;
        if (displayMode === "limit") itemCount = Math.min(displayLimit, items.length);
        if (displayMode === "expand" && displayLimit !== null) {
          itemCount = Math.min(displayLimit, items.length);
        }
        var visibleCount = displayMode === "expand"
          ? Math.min(initialVisible, itemCount)
          : itemCount;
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
        if (displayMode === "expand" && itemCount > visibleCount) {
          var button = document.createElement("button");
          button.type = "button";
          button.className = "anki-field-list__toggle";
          button.setAttribute("data-anki-list-toggle", "");
          button.setAttribute("aria-expanded", "false");
          button.setAttribute("aria-label", "Show " + (itemCount - visibleCount) + " more items");
          button.textContent = "Show " + (itemCount - visibleCount) + " more";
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
          previous.textContent = "‹";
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
          next.textContent = "›";
          navigation.appendChild(next);
          var component = container.parentNode;
          var titleRow = component && component.querySelector
            ? component.querySelector(".anki-component__heading") ||
              component.querySelector(".anki-component__title-row")
            : null;
          if (titleRow) titleRow.appendChild(navigation);
          else container.appendChild(navigation);
        }
        container.setAttribute("data-anki-list-processed", "true");
      }

      var toggle = container.querySelector("[data-anki-list-toggle]");
      if (toggle) {
        var renderedList = container.querySelector(".anki-field-list__items");
        var hiddenAfterText = container.getAttribute("data-initial-visible");
        if (hiddenAfterText === null) hiddenAfterText = container.getAttribute("data-display-count");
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
            var hiddenCount = Math.max(0, renderedList.children.length - hiddenAfter);
            toggle.textContent = expanded ? "Show " + hiddenCount + " more" : "Show less";
            toggle.setAttribute(
              "aria-label",
              expanded ? "Show " + hiddenCount + " more items" : "Show fewer list items"
            );
          }
        );
      }

      navigation = navigation || container.querySelector("[data-anki-list-step-navigation]");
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
          position.textContent = current < 0
            ? "0 / 0"
            : (current + 1) + " / " + stepItems.length;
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

      var actionScope = container.getAttribute("data-anki-action-scope");
      if (actionScope && typeof window.AnkiTemplate.registerAction === "function") {
        if (navigation) {
          window.AnkiTemplate.registerAction(
            container,
            actionScope + ".next",
            function () {
              var button = container.querySelector("[data-anki-list-step-next]");
              if (!button || button.disabled) return Boolean(button);
              button.click();
              return true;
            }
          );
          window.AnkiTemplate.registerAction(
            container,
            actionScope + ".previous",
            function () {
              var button = container.querySelector("[data-anki-list-step-previous]");
              if (!button || button.disabled) return Boolean(button);
              button.click();
              return true;
            }
          );
        }
        if (toggle) {
          window.AnkiTemplate.registerAction(
            container,
            actionScope + ".expand",
            function () {
              if (toggle.getAttribute("aria-expanded") !== "true") toggle.click();
              return true;
            }
          );
        }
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
  display: block;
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
.anki-component__heading {
  position: relative;
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr);
  align-items: center;
  gap: 0.35rem;
  margin-bottom: 0.4rem;
  padding-bottom: 0.3rem;
  border-bottom: 1px solid #e1e5e2;
}
.anki-component__eyebrow {
  margin: 0 0 0.25rem;
  color: #728087;
  font-size: 0.66rem;
  font-weight: 700;
  letter-spacing: 0.13em;
  line-height: 1.4;
  text-transform: uppercase;
}
.anki-component__heading .anki-component__eyebrow {
  grid-column: 1;
  grid-row: 1;
  min-width: 0;
  margin: 0;
}
.anki-component__title {
  margin: 0;
  color: #25353c;
  font-size: clamp(1.25rem, 3vw, 1.65rem);
  font-weight: 620;
  letter-spacing: -0.025em;
  line-height: 1.25;
}
.anki-component__heading .anki-component__title {
  grid-column: 3;
  grid-row: 1;
  min-width: 0;
  color: #587b70;
  font-size: 0.78rem;
  letter-spacing: 0.06em;
  line-height: 1.35;
  text-align: right;
  text-transform: uppercase;
  overflow-wrap: anywhere;
}
.anki-component__title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.25rem 0.75rem;
  margin-bottom: 0.25rem;
}
.anki-component--definition-list,
.anki-component--example-list {
  margin: 0 0 0.9rem;
  padding: 0;
  border: 0;
  border-radius: 0;
  background: transparent;
  box-shadow: none;
}
.anki-component--mnemonic {
  margin: 0 0 0.9rem;
  padding: clamp(0.75rem, 2.5vw, 1.1rem);
  border: 1px solid #e1e5e2;
  border-radius: 0.75rem;
  background: #fff;
}
.anki-component-card--back .anki-component--definition-list,
.anki-component-card--back .anki-component--example-list,
.anki-component-card--back .anki-component--mnemonic {
  padding: clamp(0.75rem, 2.5vw, 1.1rem);
  border: 1px solid #e1e5e2;
  border-radius: 0.75rem;
  background: #fff;
  box-shadow: none;
}
.anki-component__list {
  margin-top: 0.4rem;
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
  padding: 0.55rem 0.75rem;
  border-left: 3px solid #587b70;
  border-radius: 0.25rem 0.65rem 0.65rem 0.25rem;
  background: #f2f6f3;
}
.anki-field-list__item--example {
  padding: 0.4rem 0;
  color: #46575c;
}
.anki-field-list__item--mnemonic,
.anki-field-list__item--callout {
  padding: 0.8rem 1rem;
  border: 1px dashed #b5a16e;
  border-radius: 0.65rem;
  background: #fbf8ef;
  color: #574d35;
}
.anki-field-list__toggle {
  min-height: 40px;
  margin-top: 0.5rem;
  padding: 0.25rem 0;
  border: 0;
  background: transparent;
  color: #728087;
  font: inherit;
  font-size: 0.82rem;
  cursor: pointer;
}
.anki-field-list__toggle:hover { color: #304941; }
.anki-field-list__toggle:focus-visible,
.anki-field-list__step-button:focus-visible {
  outline: 2px solid #587b70;
  outline-offset: 3px;
}
.anki-field-list__step-navigation {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.1rem;
  margin: 0;
  flex: 0 0 auto;
}
.anki-component__title-row .anki-field-list__step-navigation {
  position: static;
  transform: none;
  grid-column: auto;
  grid-row: auto;
  justify-self: auto;
  margin: 0 0 0 auto;
}
.anki-field-list__step-button {
  box-sizing: border-box;
  min-width: 32px;
  min-height: 28px;
  padding: 0.25rem 0.65rem;
  border: 0;
  border-radius: 0.5rem;
  background: transparent;
  color: #899391;
  font: inherit;
  font-size: 1.35rem;
  line-height: 1;
  cursor: pointer;
}
.anki-field-list__step-button:hover:not(:disabled) { color: #344a43; }
.anki-field-list__step-button:disabled {
  color: #bdc4c1;
  cursor: default;
}
.anki-field-list__step-position {
  color: #899391;
  font-size: 0.78rem;
  font-variant-numeric: tabular-nums;
}
@media (max-width: 480px) {
  .anki-component-card { padding: 1rem; }
  .anki-field-list__step-button { min-width: 44px; min-height: 44px; }
}
.anki-component-header {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) minmax(0, 1fr);
  align-items: center;
  gap: 0.5rem;
  margin: 0 0 1.5rem;
  padding: 0.2rem 0 0.75rem;
  border-bottom: 1px solid #e1e5e2;
  color: #788580;
  font-size: 0.72rem;
  font-weight: 560;
  letter-spacing: 0.045em;
}
.anki-component-header__item {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.anki-component-header__item--left { grid-column: 1; justify-self: start; text-align: left; }
.anki-component-header__item--center { grid-column: 2; justify-self: center; text-align: center; }
.anki-component-header__item--right { grid-column: 3; justify-self: end; text-align: right; }
.anki-component-header__item--level {
  padding: 0.16rem 0.45rem;
  border-radius: 999px;
  background: #e9efec;
  color: #526a60;
  letter-spacing: 0.04em;
}
.anki-back-context--compact {
  margin: 0 0 1.25rem;
  color: #64736f;
  font-size: clamp(1.05rem, 3vw, 1.45rem);
  font-weight: 560;
  letter-spacing: -0.025em;
  line-height: 1.25;
  overflow-wrap: anywhere;
}
.nightMode .anki-component-card {
  color: #e7ecec;
  background: #1d272c;
}
.nightMode .anki-component--term h1,
.nightMode .anki-component__title { color: #f1f3f1; }
.nightMode .anki-component__heading .anki-component__title { color: #a9c5b9; }
.nightMode .anki-component-header {
  border-color: #354146;
  color: #a9b8b7;
}
.nightMode .anki-component-header__item--level {
  background: #34423e;
  color: #c4d9d1;
}
.nightMode .anki-back-context--compact { color: #b6c3c0; }
.nightMode .anki-component--definition-list,
.nightMode .anki-component--example-list {
  border-color: transparent;
  background: transparent;
  box-shadow: none;
}
.nightMode .anki-component--mnemonic {
  border-color: #354146;
  background: #263237;
}
.nightMode .anki-component-card--back .anki-component--definition-list,
.nightMode .anki-component-card--back .anki-component--example-list,
.nightMode .anki-component-card--back .anki-component--mnemonic {
  border-color: #354146;
  background: #263237;
}
.nightMode .anki-field-list__item--definition {
  border-left-color: #91b6a8;
  background: #2d403d;
}
.nightMode .anki-field-list__item--example {
  color: #d6dfdd;
}
.nightMode .anki-field-list__item--mnemonic,
.nightMode .anki-field-list__item--callout {
  border-color: #8d805b;
  background: #39362b;
  color: #e4d7b1;
}
.nightMode .anki-field-list__toggle {
  color: #a9b8b7;
}
.nightMode .anki-field-list__step-button {
  color: #a9b8b7;
}
.nightMode .anki-field-list__step-button:hover:not(:disabled) { color: #e7ecec; }
.nightMode .anki-field-list__step-button:disabled { color: #596764; }
.nightMode .anki-field-list__toggle:hover { color: #e7ecec; }
.nightMode .anki-field-list__step-position { color: #a9b8b7; }
.nightMode .anki-component__heading { border-bottom-color: #354146; }
"""


def must_mapping(value, name):
    if not isinstance(value, dict):
        raise ValueError("'{}' must be a JSON object".format(name))


def must_string(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("'{}' must be a non-empty string".format(name))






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


def _component_javascript_source(
    javascript,
    include_field_list_renderer,
    include_interaction_runtime,
    interaction_config,
):
    user_javascript = javascript if javascript and javascript.strip() else ""
    safe_javascript = re.sub(
        r"</script", r"<\\/script", user_javascript, flags=re.IGNORECASE
    )
    script_source = ANKI_TEMPLATE_JS_BOOTSTRAP
    if include_interaction_runtime:
        script_source += INTERACTION_RUNTIME_JS
    if include_field_list_renderer:
        script_source += FIELD_LIST_RENDERER_JS
    if safe_javascript:
        script_source += "(function () {\n" + safe_javascript + "\n}).call(window);\n"
    if interaction_config is not None:
        serialized = json.dumps(interaction_config, ensure_ascii=True, separators=(",", ":"))
        serialized = serialized.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
        script_source += "window.AnkiTemplate.configureInteractions(" + serialized + ");\n"
    return script_source


def _inline_javascript(
    template,
    javascript,
    include_field_list_renderer=False,
    include_interaction_runtime=False,
    interaction_config=None,
):
    user_javascript = javascript if javascript and javascript.strip() else ""
    if not include_field_list_renderer and not include_interaction_runtime and not user_javascript and interaction_config is None:
        return template

    script_source = _component_javascript_source(
        javascript,
        include_field_list_renderer,
        include_interaction_runtime,
        interaction_config,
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
            "6. Add your note content separately in Anki; this generator creates templates only.",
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
        "mode", "schema_version", "name", "theme", "front", "back", "fields",
        "back_context", "header", "interaction", "javascript",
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
        action_scopes = set()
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
                    {
                        "id", "separator", "limit", "overflow", "display",
                        "item_mode", "item_style", "label",
                    }
                )
                default_item_style = {
                    "definition_list": "definition",
                    "example_list": "example",
                    "mnemonic": "mnemonic",
                }[component_type]
                item_style = component.get("item_style", default_item_style)
                if not isinstance(item_style, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", item_style):
                    raise ValueError("'{}.item_style' must contain only letters, digits, '_' or '-'".format(label))
                component_id = component.get("id")
                if component_id is not None and (
                    not isinstance(component_id, str)
                    or not re.fullmatch(r"[a-z][a-z0-9_-]*", component_id)
                ):
                    raise ValueError(
                        "'{}.id' must use lowercase letters, digits, '_' or '-' and start with a letter".format(label)
                    )
                action_scope = component_id or re.sub(
                    r"[^a-z0-9_-]+", "-", field_name.lower()
                ).strip("-")
                if not action_scope:
                    action_scope = "list-{}-{}".format(side, index + 1)
                if action_scope in action_scopes:
                    raise ValueError(
                        "Duplicate repeatable action scope {!r} on {}; assign distinct component ids".format(
                            action_scope, side
                        )
                    )
                action_scopes.add(action_scope)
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
                    unknown_display_keys = sorted(
                        set(display) - {"mode", "count", "initial_visible", "limit"}
                    )
                    if unknown_display_keys:
                        raise ValueError(
                            "Unsupported option(s) in {}.display: {}".format(
                                label, ", ".join(unknown_display_keys)
                            )
                        )
                    display_mode = display.get("mode", "expand")
                    if display_mode not in ("all", "limit", "expand", "step"):
                        raise ValueError(
                            "'{}.display.mode' must be 'all', 'limit', 'expand', or 'step'".format(label)
                        )
                    if "count" in display and (
                        "initial_visible" in display or "limit" in display
                    ):
                        raise ValueError(
                            "'{}.display.count' cannot be combined with 'initial_visible' or 'limit'".format(label)
                        )
                    if "count" in display:
                        # Compatibility with the first Component Mode display API.
                        if display_mode == "expand":
                            initial_visible = display["count"]
                            max_items = None
                        elif display_mode == "limit":
                            initial_visible = None
                            max_items = display["count"]
                        else:
                            raise ValueError(
                                "'{}.display.count' is only valid for 'limit' and 'expand'".format(label)
                            )
                    elif display_mode == "expand":
                        initial_visible = display.get("initial_visible", 1)
                        max_items = display.get("limit")
                    elif display_mode == "limit":
                        initial_visible = None
                        max_items = display.get("limit")
                    else:
                        initial_visible = None
                        max_items = None
                        if "initial_visible" in display or "limit" in display:
                            raise ValueError(
                                "'{}.display.initial_visible' and 'limit' are only valid for 'expand' or 'limit'".format(label)
                            )

                    if display_mode == "limit" and max_items is None:
                        raise ValueError("'{}.display.limit' is required for mode 'limit'".format(label))
                    for count_name, count_value in (
                        ("initial_visible", initial_visible), ("limit", max_items)
                    ):
                        if count_value is not None and (
                            not isinstance(count_value, int)
                            or isinstance(count_value, bool)
                            or count_value < 1
                        ):
                            raise ValueError(
                                "'{}.display.{}' must be a positive integer".format(label, count_name)
                            )
                    if (
                        display_mode == "expand"
                        and max_items is not None
                        and max_items < initial_visible
                    ):
                        raise ValueError(
                            "'{}.display.limit' cannot be less than 'initial_visible'".format(label)
                        )
                    legacy_overflow = {
                        "all": "all", "limit": "hide", "expand": "expand", "step": "all"
                    }[display_mode]
                else:
                    has_legacy_display = "limit" in component or "overflow" in component
                    limit = component.get("limit", "all")
                    if limit != "all" and (
                        not isinstance(limit, int) or isinstance(limit, bool) or limit < 1
                    ):
                        raise ValueError("'{}.limit' must be a positive integer or 'all'".format(label))
                    if not has_legacy_display:
                        display_mode = "expand"
                        initial_visible = 1
                        max_items = None
                        legacy_overflow = "expand"
                    else:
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
                        if display_mode == "expand":
                            initial_visible = limit
                            max_items = None
                        elif display_mode == "limit":
                            initial_visible = None
                            max_items = limit
                        else:
                            initial_visible = None
                            max_items = None
                item_mode = component.get("item_mode", "text")
                if item_mode not in ("text", "html"):
                    raise ValueError("'{}.item_mode' must be 'text' or 'html'".format(label))
                normalized_component.update(
                    {
                        "separator": separator,
                        "display_mode": display_mode,
                        "initial_visible": initial_visible,
                        "display_limit": max_items,
                        "legacy_overflow": legacy_overflow,
                        "item_mode": item_mode,
                        "item_style": item_style,
                        "action_scope": action_scope,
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

    front_field_names = {component["field"] for component in normalized_sides["front"]}
    back_context_config = config.get("back_context")
    if back_context_config is None:
        # Configurations created before back_context always included FrontSide.
        back_context = {"mode": "full", "field": None, "style": None}
    else:
        must_mapping(back_context_config, "back_context")
        unknown_context_keys = sorted(set(back_context_config) - {"mode", "field", "style"})
        if unknown_context_keys:
            raise ValueError(
                "Unsupported option(s) in back_context: {}".format(", ".join(unknown_context_keys))
            )
        context_mode = back_context_config.get("mode")
        if context_mode not in ("none", "primary", "full"):
            raise ValueError("'back_context.mode' must be 'none', 'primary', or 'full'")
        context_field = back_context_config.get("field")
        context_style = back_context_config.get("style")
        if context_mode == "primary":
            must_string(context_field, "back_context.field")
            if any(char in context_field for char in "{}<>") or any(
                ord(char) < 32 for char in context_field
            ):
                raise ValueError("'back_context.field' contains unsupported characters")
            if context_field not in front_field_names:
                raise ValueError("'back_context.field' must reference a field used on Front")
            context_style = context_style or "compact"
            if context_style != "compact":
                raise ValueError("'back_context.style' must be 'compact'")
            if context_field not in field_names:
                field_names.append(context_field)
        elif "field" in back_context_config or "style" in back_context_config:
            raise ValueError("'back_context.field' and 'style' are only valid for mode 'primary'")
        back_context = {
            "mode": context_mode,
            "field": context_field,
            "style": context_style,
        }

    header_config = config.get("header")
    header = {"enabled": False, "show_on": [], "items": []}
    if header_config is not None:
        must_mapping(header_config, "header")
        unknown_header_keys = sorted(set(header_config) - {"enabled", "show_on", "items"})
        if unknown_header_keys:
            raise ValueError(
                "Unsupported option(s) in header: {}".format(", ".join(unknown_header_keys))
            )
        enabled = header_config.get("enabled", True)
        if not isinstance(enabled, bool):
            raise ValueError("'header.enabled' must be a boolean")
        show_on = header_config.get("show_on", ["front", "back"])
        if (
            not isinstance(show_on, list)
            or any(side not in ("front", "back") for side in show_on)
            or len(show_on) != len(set(show_on))
        ):
            raise ValueError("'header.show_on' must be a unique array containing 'front' and/or 'back'")
        items = header_config.get("items", [])
        if not isinstance(items, list):
            raise ValueError("'header.items' must be an array")
        normalized_items = []
        for index, item in enumerate(items):
            item_label = "header.items[{}]".format(index)
            must_mapping(item, item_label)
            item_type = item.get("type")
            if item_type == "text":
                allowed_item_keys = {"type", "text", "position", "style"}
                must_string(item.get("text"), item_label + ".text")
            elif item_type == "field":
                allowed_item_keys = {"type", "field", "position", "style"}
                header_field = item.get("field")
                must_string(header_field, item_label + ".field")
                if any(char in header_field for char in "{}<>") or any(
                    ord(char) < 32 for char in header_field
                ):
                    raise ValueError("'{}.field' contains unsupported characters".format(item_label))
                if enabled and header_field not in field_names:
                    field_names.append(header_field)
            else:
                raise ValueError("'{}.type' must be 'text' or 'field'".format(item_label))
            unknown_item_keys = sorted(set(item) - allowed_item_keys)
            if unknown_item_keys:
                raise ValueError(
                    "Unsupported option(s) in {}: {}".format(
                        item_label, ", ".join(unknown_item_keys)
                    )
                )
            position = item.get("position", "left")
            if position not in ("left", "center", "right"):
                raise ValueError("'{}.position' must be 'left', 'center', or 'right'".format(item_label))
            style = item.get("style")
            if style is not None and (
                not isinstance(style, str)
                or not re.fullmatch(r"[A-Za-z0-9_-]+", style)
            ):
                raise ValueError("'{}.style' must contain only letters, digits, '_' or '-'".format(item_label))
            normalized_item = dict(item)
            normalized_item["position"] = position
            if style is not None:
                normalized_item["style"] = style
            normalized_items.append(normalized_item)
        header = {"enabled": enabled, "show_on": show_on, "items": normalized_items}

    javascript_path = config.get("javascript")
    if javascript_path is not None:
        must_string(javascript_path, "javascript")
        if Path(javascript_path).is_absolute():
            raise ValueError("'javascript' must be relative to template.json")

    interaction = None
    if "interaction" in config:
        interaction_config = config["interaction"]
        must_mapping(interaction_config, "interaction")
        unknown_interaction_keys = sorted(
            set(interaction_config) - {"keyboard", "user_actions"}
        )
        if unknown_interaction_keys:
            raise ValueError(
                "Unsupported option(s) in interaction: {}".format(
                    ", ".join(unknown_interaction_keys)
                )
            )

        available_scoped_actions = {}
        for side_components in normalized_sides.values():
            for component in side_components:
                if component["type"] not in COMPONENT_LIST_TYPES:
                    continue
                actions = available_scoped_actions.setdefault(
                    component["action_scope"], set()
                )
                if component["display_mode"] == "step":
                    actions.update(("next", "previous"))
                if component["display_mode"] == "expand":
                    actions.add("expand")

        def validate_interaction_action(action, label):
            must_string(action, label)
            if action in ("audio.replay", "card.scroll_up", "card.scroll_down"):
                return
            if action.startswith("custom.") and re.fullmatch(
                r"custom\.[A-Za-z_$][A-Za-z0-9_$]*", action
            ):
                return
            if "." in action:
                scope, action_name = action.rsplit(".", 1)
                if action_name in available_scoped_actions.get(scope, set()):
                    return
            raise ValueError("'{}' references an unavailable action {!r}".format(label, action))

        keyboard = interaction_config.get("keyboard", [])
        if not isinstance(keyboard, list):
            raise ValueError("'interaction.keyboard' must be an array")
        normalized_keyboard = []
        seen_chords = set()
        for index, binding in enumerate(keyboard):
            label = "interaction.keyboard[{}]".format(index)
            must_mapping(binding, label)
            allowed_binding_keys = {
                "key", "action", "ctrl", "alt", "shift", "prevent_default"
            }
            unknown_binding_keys = sorted(set(binding) - allowed_binding_keys)
            if unknown_binding_keys:
                raise ValueError(
                    "Unsupported option(s) in {}: {}".format(
                        label, ", ".join(unknown_binding_keys)
                    )
                )
            key = binding.get("key")
            must_string(key, label + ".key")
            if len(key) > 30 or any(ord(char) < 32 and char != "\t" for char in key):
                raise ValueError("'{}.key' must be a browser keyboard key name".format(label))
            action = binding.get("action")
            validate_interaction_action(action, label + ".action")
            normalized_binding = {"key": key, "action": action}
            for modifier in ("ctrl", "alt", "shift", "prevent_default"):
                value = binding.get(modifier, False)
                if not isinstance(value, bool):
                    raise ValueError("'{}.{}' must be a boolean".format(label, modifier))
                normalized_binding[modifier] = value
            canonical_key = key.lower() if len(key) == 1 else key
            chord = (
                canonical_key,
                normalized_binding["ctrl"],
                normalized_binding["alt"],
                normalized_binding["shift"],
            )
            if chord in seen_chords:
                raise ValueError("Duplicate keyboard chord in {}: {!r}".format(label, key))
            seen_chords.add(chord)
            normalized_keyboard.append(normalized_binding)

        user_actions_config = interaction_config.get("user_actions", {})
        must_mapping(user_actions_config, "interaction.user_actions")
        normalized_user_actions = {}
        for slot, action in user_actions_config.items():
            if slot not in {str(number) for number in range(1, 9)}:
                raise ValueError("'interaction.user_actions' keys must be strings '1' through '8'")
            validate_interaction_action(action, "interaction.user_actions." + slot)
            normalized_user_actions[slot] = action
        interaction = {
            "keyboard": normalized_keyboard,
            "user_actions": normalized_user_actions,
        }

    if not field_names:
        raise ValueError("At least one component is required")
    return (
        field_names,
        normalized_sides["front"],
        normalized_sides["back"],
        back_context,
        header,
        interaction,
    )


def _component_field_guard(field_name, markup):
    return "{{#" + field_name + "}}" + markup + "{{/" + field_name + "}}"


def _repeatable_component_markup(component, style):
    field_name = component["field"]
    initial_visible = component["initial_visible"]
    display_limit = component["display_limit"]
    preserve_html_wrappers = (
        style == "example"
        and component["display_mode"] == "step"
        and component["item_mode"] == "html"
    )
    item_style = component.get("item_style", style)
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
        'data-item-style="{}"'.format(item_style),
        'data-item-mode="{}"'.format(component["item_mode"]),
        'data-item-label="{}"'.format(item_labels[style]),
        'data-anki-action-scope="{}"'.format(
            html.escape(component["action_scope"], quote=True)
        ),
    ]
    if preserve_html_wrappers:
        attributes.append('data-preserve-html-wrappers="true"')
    if initial_visible is not None:
        attributes.append('data-initial-visible="{}"'.format(initial_visible))
        attributes.append('data-max-items="{}"'.format(initial_visible))
    if display_limit is not None:
        attributes.append('data-display-limit="{}"'.format(display_limit))
        if component["display_mode"] == "limit":
            attributes.append('data-max-items="{}"'.format(display_limit))
    return '<div ' + " ".join(attributes) + '>{{' + field_name + '}}</div>'


def render_term_component(component):
    field_name = component["field"]
    markup = (
        '<header class="anki-component anki-component--term">'
        '<p class="anki-component__eyebrow">TERM</p>'
        '<h1>{{' + field_name + "}}</h1></header>"
    )
    return _component_field_guard(field_name, markup)


def _repeatable_component_heading(component, component_type, legacy=None):
    if legacy:
        eyebrow, default_label = legacy
        return (
            '<p class="anki-component__eyebrow">{}</p>'
            '<div class="anki-component__title-row">'
            '<h2 class="anki-component__title">{}</h2></div>'.format(
                eyebrow, html.escape(component.get("label", default_label))
            )
        )
    field_label = component.get("label")
    if not field_label:
        field_label = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", component["field"])
        field_label = re.sub(r"[_-]+", " ", field_label)
    return (
        '<div class="anki-component__heading">'
        '<p class="anki-component__eyebrow">{}</p>'
        '<h2 class="anki-component__title">{}</h2></div>'.format(
            component_type, html.escape(field_label)
        )
    )


def render_definition_list_component(component, *, legacy_heading=False):
    content = (
        '<section class="anki-component anki-component--definition-list">'
        + _repeatable_component_heading(
            component,
            "DEFINITION",
            ("CORE", "Definitions") if legacy_heading else None,
        )
        + _repeatable_component_markup(component, "definition")
        + "</section>"
    )
    return _component_field_guard(component["field"], content)


def render_example_list_component(component, *, legacy_heading=False):
    content = (
        '<section class="anki-component anki-component--example-list">'
        + _repeatable_component_heading(
            component,
            "EXAMPLE",
            ("IN CONTEXT", "Examples") if legacy_heading else None,
        )
        + _repeatable_component_markup(component, "example")
        + "</section>"
    )
    return _component_field_guard(component["field"], content)


def render_mnemonic_component(component, *, legacy_heading=False):
    content = (
        '<aside class="anki-component anki-component--mnemonic">'
        + _repeatable_component_heading(
            component,
            "HINT",
            ("MEMORY", "Mnemonics") if legacy_heading else None,
        )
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


def render_component_for_side(component, side):
    renderer = COMPONENT_RENDERERS[component["type"]]
    if side == "front" and component["type"] in COMPONENT_LIST_TYPES:
        return renderer(component, legacy_heading=True)
    return renderer(component)


def render_component_header(header):
    if not header["enabled"] or not header["items"]:
        return ""
    rendered_items = []
    for item in header["items"]:
        classes = [
            "anki-component-header__item",
            "anki-component-header__item--" + item["position"],
        ]
        if item.get("style"):
            classes.append("anki-component-header__item--" + item["style"])
        class_attribute = html.escape(" ".join(classes), quote=True)
        if item["type"] == "text":
            rendered_items.append(
                '<span class="{}">{}</span>'.format(
                    class_attribute, html.escape(item["text"])
                )
            )
        else:
            field_name = item["field"]
            rendered_items.append(
                "{{#" + field_name + '}}<span class="' + class_attribute + '">{{'
                + field_name + "}}</span>{{/" + field_name + "}}"
            )
    return (
        '<header class="anki-component-header" aria-label="Card metadata">'
        + "".join(rendered_items)
        + "</header>"
    )


def render_back_context(back_context):
    if back_context["mode"] != "primary":
        return ""
    field_name = back_context["field"]
    markup = (
        '<aside class="anki-back-context anki-back-context--compact">'
        '<span class="anki-back-context__value">{{' + field_name + "}}</span></aside>"
    )
    return _component_field_guard(field_name, markup)


def generate_component_template(config, output_root, config_path=None):
    (
        field_names,
        front_components,
        back_components,
        back_context,
        header,
        interaction,
    ) = validate_component_config(config)
    user_javascript = None
    if config.get("javascript") is not None:
        if config_path is None:
            raise ValueError("'config_path' is required when Component Mode uses 'javascript'")
        user_javascript = _read_custom_template_resource(
            Path(config_path), Path(config["javascript"])
        )
    front_markup = "\n".join(
        render_component_for_side(component, "front")
        for component in front_components
    )
    back_markup = "\n".join(
        render_component_for_side(component, "back")
        for component in back_components
    )
    front_header = (
        render_component_header(header) if "front" in header["show_on"] else ""
    )
    # Full context already carries the Front header through {{FrontSide}}.
    back_header_visible = "back" in header["show_on"] and not (
        back_context["mode"] == "full" and "front" in header["show_on"]
    )
    back_header = render_component_header(header) if back_header_visible else ""
    front_template = (
        '<main class="anki-component-card anki-component-card--front">\n'
        + front_header
        + front_markup
        + "\n</main>"
    )
    front_side = "{{FrontSide}}" if back_context["mode"] == "full" else ""
    back_template = (
        front_side + "\n"
        '<main class="anki-component-card anki-component-card--back">\n'
        + back_header
        + render_back_context(back_context)
        + back_markup
        + "\n</main>"
    )
    front_has_lists = any(
        component["type"] in COMPONENT_LIST_TYPES for component in front_components
    )
    back_has_lists = any(
        component["type"] in COMPONENT_LIST_TYPES for component in back_components
    )
    include_interaction_runtime = bool(
        front_has_lists or back_has_lists or interaction is not None or user_javascript
    )
    front_output = _inline_javascript(
        front_template,
        user_javascript,
        include_field_list_renderer=front_has_lists,
        include_interaction_runtime=include_interaction_runtime,
        interaction_config=interaction,
    )
    back_output = _inline_javascript(
        back_template,
        user_javascript,
        include_field_list_renderer=back_has_lists
        or (front_has_lists and "{{FrontSide}}" in back_template),
        include_interaction_runtime=include_interaction_runtime,
        interaction_config=interaction,
    )

    output_dir = output_root / config["name"]
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "front.html").write_text(front_output, encoding="utf-8", newline="")
    (output_dir / "back.html").write_text(back_output, encoding="utf-8", newline="")
    (output_dir / "styling.css").write_text(
        COMPONENT_EDITORIAL_CSS, encoding="utf-8", newline=""
    )
    if include_interaction_runtime or user_javascript:
        javascript = _component_javascript_source(
            user_javascript,
            front_has_lists or back_has_lists,
            include_interaction_runtime,
            interaction,
        )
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
            "Generated JavaScript is embedded automatically; do not install javascript.js separately.",
        ]
    )
    (output_dir / "INSTALL.txt").write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline=""
    )
    return output_dir






































def main():
    parser = argparse.ArgumentParser(description="Generate Anki card templates")
    subparsers = parser.add_subparsers(dest="command", required=True)
    generate_parser = subparsers.add_parser("generate", help="generate Anki templates")
    generate_parser.add_argument("config", type=Path)
    generate_parser.add_argument("--output", type=Path, default=Path("generated"))
    args = parser.parse_args()

    with args.config.open("r", encoding="utf-8") as handle:
        config = json.load(handle)
    if isinstance(config, dict) and config.get("mode") == "custom_html":
        output_dir = generate_custom_html(config, args.config.resolve(), args.output)
        print("Generated templates in", output_dir)
        return
    if isinstance(config, dict) and (
        config.get("mode") == "component"
        or ("front" in config and "back" in config and "fields" not in config)
    ):
        output_dir = generate_component_template(config, args.output, args.config.resolve())
        print("Generated component template in", output_dir)
        return
    raise ValueError("Config must use Component Mode or mode: 'custom_html'")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, json.JSONDecodeError, OSError) as error:
        print("Error: {}".format(error), file=sys.stderr)
        raise SystemExit(1)
