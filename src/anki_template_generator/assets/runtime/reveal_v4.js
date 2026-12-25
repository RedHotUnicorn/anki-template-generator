/* Component Mode v4 Reveal task runtime. */
(function (root) {
  "use strict";

  var api = root.AnkiTemplateV4Reveal = root.AnkiTemplateV4Reveal || {};

  function object(value) {
    return Boolean(value) && typeof value === "object" && !Array.isArray(value);
  }

  function fail(code, message) {
    return { valid: false, errors: [{ code: code, message: message }] };
  }

  function parseData(config, rawValue, random) {
    if (!object(config) || typeof config.id !== "string" ||
        !/^[a-z][a-z0-9_-]*$/.test(config.id) || !object(config.source) ||
        typeof config.source.field !== "string" || !config.source.field ||
        typeof config.source.separator !== "string" || !config.source.separator) {
      return fail("REVEAL_CONFIG_INVALID", "Reveal configuration or List source is invalid.");
    }
    if (typeof config.placeholder !== "string" ||
        ["stop", "cycle"].indexOf(config.behavior) === -1 ||
        ["original", "random"].indexOf(config.order) === -1) {
      return fail("REVEAL_OPTIONS_INVALID", "Reveal placeholder, behavior, or order is invalid.");
    }

    var content = root.AnkiTemplateV4Content;
    if (!content || typeof content.splitList !== "function" ||
        typeof content.orderItems !== "function") {
      return fail("REVEAL_PARSER_MISSING", "The v4 Content/List parser must load before Reveal.");
    }

    var items;
    try {
      items = content.splitList(
        typeof rawValue === "string" ? rawValue : "",
        config.source.separator
      );
      items = content.orderItems(items, config.order, null, random);
    } catch (error) {
      return fail(
        "REVEAL_LIST_INVALID",
        error && error.message ? error.message : "Reveal List could not be parsed."
      );
    }
    return {
      valid: true,
      errors: [],
      id: config.id,
      placeholder: config.placeholder,
      behavior: config.behavior,
      order: config.order,
      actionScope: "reveal." + config.id,
      items: items
    };
  }

  function createController(items, behavior, onChange) {
    var values = Array.isArray(items) ? items.slice() : [];
    var mode = behavior === "cycle" ? "cycle" : "stop";
    var index = -1;

    function snapshot() {
      return {
        index: index,
        item: index >= 0 && index < values.length ? values[index] : null,
        count: values.length,
        revealed: index < 0 ? 0 : index + 1
      };
    }

    function notify() {
      if (typeof onChange === "function") onChange(snapshot());
    }

    function next() {
      if (!values.length) return false;
      if (index >= values.length - 1) {
        if (mode === "stop") return false;
        index = 0;
      } else {
        index += 1;
      }
      notify();
      return true;
    }

    function previous() {
      if (index <= 0) return false;
      index -= 1;
      notify();
      return true;
    }

    return {
      next: next,
      previous: previous,
      getState: snapshot
    };
  }

  function getNodes(scope, selector) {
    var nodes = [];
    if (!scope) return nodes;
    if (typeof scope.matches === "function" && scope.matches(selector)) nodes.push(scope);
    if (typeof scope.querySelectorAll === "function") {
      Array.prototype.push.apply(nodes, scope.querySelectorAll(selector));
    }
    return nodes;
  }

  function warn(code, message, context) {
    var templateApi = root.AnkiTemplate;
    if (templateApi && typeof templateApi.reportDiagnostic === "function") {
      templateApi.reportDiagnostic("WARNING", code, message, context || {});
    } else if (root.console && typeof root.console.warn === "function") {
      root.console.warn("Anki Template Generator v4 [" + code + "]: " + message);
    }
  }

  function showError(host, message) {
    host.setAttribute("data-atg-v4-error", "true");
    var previous = host.querySelector("[data-atg-v4-reveal-previous]");
    var button = host.querySelector("[data-atg-v4-reveal-next]");
    if (previous) previous.hidden = true;
    if (button) button.hidden = true;
    var status = host.ownerDocument.createElement("p");
    status.className = "atg-v4-reveal__error";
    status.setAttribute("role", "status");
    status.textContent = message;
    host.appendChild(status);
  }

  function renderState(host, parsed, state) {
    var previous = host.querySelector("[data-atg-v4-reveal-previous]");
    var button = host.querySelector("[data-atg-v4-reveal-next]");
    var value = host.querySelector("[data-atg-v4-reveal-value]");
    var counter = host.querySelector("[data-atg-v4-reveal-counter]");
    if (!previous || !button || !value || !counter) return;

    if (state.item === null) value.textContent = parsed.placeholder;
    else value.innerHTML = state.item;
    counter.textContent = state.revealed + " / " + state.count;

    previous.disabled = state.index <= 0;
    previous.setAttribute(
      "aria-label",
      state.index <= 0
        ? "No previous hint"
        : "Previous hint (" + state.index + " of " + state.count + ")"
    );

    button.disabled = parsed.behavior === "stop" &&
      state.index === state.count - 1;
    if (state.index < 0) {
      button.setAttribute("aria-label", "Reveal first hint (0 of " + state.count + ")");
    } else if (button.disabled) {
      button.setAttribute("aria-label", "Last hint (" + state.count + " of " + state.count + ")");
    } else {
      button.setAttribute(
        "aria-label",
        "Hint " + state.revealed + " of " + state.count + ". Reveal next hint"
      );
    }
  }

  function readConfig(host) {
    var raw = host.getAttribute("data-atg-v4-reveal-config");
    if (!raw) throw new Error("Reveal configuration is missing.");
    return JSON.parse(raw);
  }

  function initializeFront(scope, options) {
    var hosts = getNodes(scope || root.document, "[data-atg-v4-reveal]");
    hosts.forEach(function (host) {
      if (host._atgV4RevealInitialized) return;
      host._atgV4RevealInitialized = true;

      try {
        var config = readConfig(host);
        var source = host.querySelector("template[data-atg-v4-reveal-source]");
        if (!source) throw new Error("Reveal List source carrier is missing.");
        var parsed = parseData(
          config,
          source.innerHTML,
          options && options.random
        );
        if (!parsed.valid) throw new Error(parsed.errors[0].message);
        if (!parsed.items.length) {
          host.hidden = true;
          warn("REVEAL_LIST_EMPTY", "Reveal was hidden because its List contains no items.", {
            taskId: config.id,
            field: config.source.field
          });
          return;
        }

        var controller = createController(parsed.items, parsed.behavior, function (state) {
          renderState(host, parsed, state);
        });
        renderState(host, parsed, controller.getState());

        var previous = host.querySelector("[data-atg-v4-reveal-previous]");
        var button = host.querySelector("[data-atg-v4-reveal-next]");
        if (!previous || !button) throw new Error("Reveal navigation controls are missing.");
        previous.hidden = false;
        button.hidden = false;
        previous.addEventListener("click", controller.previous);
        button.addEventListener("click", controller.next);

        var interactionApi = root.AnkiTemplate;
        if (interactionApi && typeof interactionApi.registerAction === "function") {
          interactionApi.registerAction(host, parsed.actionScope + ".next", controller.next);
          interactionApi.registerAction(host, parsed.actionScope + ".previous", controller.previous);
        }

        host._atgV4RevealController = controller;
      } catch (error) {
        showError(
          host,
          error && error.message ? error.message : "Reveal could not be initialized."
        );
        warn(
          "REVEAL_INITIALIZATION_FAILED",
          error && error.message ? error.message : "Reveal could not be initialized."
        );
      }
    });
  }

  api.parseData = parseData;
  api.createController = createController;
  api.initializeFront = initializeFront;

  if (root.document) {
    if (root.document.readyState === "loading" &&
        typeof root.document.addEventListener === "function") {
      root.document.addEventListener("DOMContentLoaded", function () {
        initializeFront(root.document);
      }, { once: true });
    } else {
      initializeFront(root.document);
    }
  }
})(typeof window !== "undefined" ? window : globalThis);
