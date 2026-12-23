/* Component Mode v4 Randomized Cloze selector. */
(function (root) {
  "use strict";
  var api = root.AnkiTemplateV4RandomizedCloze =
    root.AnkiTemplateV4RandomizedCloze || {};

  function object(value) {
    return Boolean(value) && typeof value === "object" && !Array.isArray(value);
  }
  function fail(code, message) {
    return { valid: false, errors: [{ code: code, message: message }] };
  }
  function clozeOrdinals(item) {
    var found = {}, match, pattern = /\{\{c([1-9][0-9]*)::/g;
    while ((match = pattern.exec(item)) !== null) found[match[1]] = true;
    return Object.keys(found).sort(function (a, b) { return Number(a) - Number(b); });
  }

  function parseData(config, rawValue, renderedValue, splitList) {
    if (!object(config) || typeof config.id !== "string" ||
        !/^[a-z][a-z0-9_-]*$/.test(config.id) ||
        typeof config.field !== "string" || !config.field ||
        typeof config.separator !== "string" || !config.separator ||
        ["random_one", "restore"].indexOf(config.mode) === -1) {
      return fail("RANDOM_CLOZE_CONFIG_INVALID", "Randomized Cloze configuration is invalid.");
    }
    if (typeof splitList !== "function") {
      return fail("RANDOM_CLOZE_PARSER_MISSING", "The v4 List parser must load before Randomized Cloze.");
    }
    var rawItems, renderedItems;
    try {
      rawItems = splitList(typeof rawValue === "string" ? rawValue : "", config.separator);
      renderedItems = splitList(typeof renderedValue === "string" ? renderedValue : "", config.separator);
    } catch (error) {
      return fail("RANDOM_CLOZE_LIST_INVALID", error && error.message ? error.message : "Cloze List parsing failed.");
    }
    if (!rawItems.length || rawItems.length !== renderedItems.length) {
      return fail("RANDOM_CLOZE_VARIANTS_INVALID", "Raw and Cloze-rendered List variants must have the same non-zero count.");
    }
    var expectedOrdinals = null;
    for (var i = 0; i < rawItems.length; i += 1) {
      var ordinals = clozeOrdinals(rawItems[i]);
      if (!ordinals.length) {
        return fail("RANDOM_CLOZE_MARKER_MISSING", "Every alternative must contain at least one native Anki cloze marker.");
      }
      if (expectedOrdinals === null) expectedOrdinals = ordinals.join(",");
      else if (expectedOrdinals !== ordinals.join(",")) {
        return fail("RANDOM_CLOZE_ORDINAL_MISMATCH", "Every alternative must use the same set of Anki cloze ordinals so Anki creates the same cards for each alternative.");
      }
    }
    return {
      valid: true, errors: [], id: config.id, field: config.field,
      mode: config.mode, rawItems: rawItems, renderedItems: renderedItems,
      count: rawItems.length
    };
  }

  function createAttempt(parsed, metadata, random) {
    if (!parsed || !parsed.valid || !object(metadata) ||
        typeof metadata.taskId !== "string" ||
        typeof metadata.attemptId !== "string" || !metadata.attemptId ||
        typeof metadata.contextSignature !== "string" || !metadata.contextSignature) {
      return fail("RANDOM_CLOZE_ATTEMPT_SOURCE_INVALID", "Valid Cloze data and attempt metadata are required.");
    }
    var value = typeof random === "function" ? random() : Math.random();
    if (!isFinite(value) || value < 0 || value >= 1) {
      return fail("RANDOM_CLOZE_RANDOM_INVALID", "Random source must return a value in [0, 1).");
    }
    return {
      valid: true, errors: [],
      state: {
        schemaVersion: 1, taskId: metadata.taskId,
        attemptId: metadata.attemptId,
        contextSignature: metadata.contextSignature,
        selectedIndex: Math.floor(value * parsed.count)
      }
    };
  }

  function validateAttempt(state, expected) {
    if (!object(state) || state.schemaVersion !== 1 ||
        typeof state.taskId !== "string" || typeof state.attemptId !== "string" ||
        typeof state.contextSignature !== "string" ||
        typeof state.selectedIndex !== "number" ||
        Math.floor(state.selectedIndex) !== state.selectedIndex) {
      return fail("RANDOM_CLOZE_ATTEMPT_INVALID", "Stored Randomized Cloze attempt has an invalid shape.");
    }
    if (expected && expected.taskId && state.taskId !== expected.taskId) {
      return fail("RANDOM_CLOZE_TASK_MISMATCH", "Stored Cloze attempt belongs to another task.");
    }
    if (expected && expected.contextSignature && state.contextSignature !== expected.contextSignature) {
      return fail("RANDOM_CLOZE_CONTEXT_MISMATCH", "Stored Cloze attempt belongs to different note data.");
    }
    if (expected && typeof expected.count === "number" &&
        (state.selectedIndex < 0 || state.selectedIndex >= expected.count)) {
      return fail("RANDOM_CLOZE_INDEX_INVALID", "Stored Cloze selection is outside the current List.");
    }
    return { valid: true, errors: [] };
  }

  function storageKey(identity, contextHash) {
    if (!object(identity) ||
        (typeof identity.cardId !== "string" && typeof identity.cardId !== "number") ||
        String(identity.cardId) === "" || typeof identity.taskId !== "string" ||
        !identity.taskId || typeof contextHash !== "string" || !contextHash) return null;
    return root.AnkiTemplateAttemptPersistence.storageKey("atg:random-cloze:v4:", {
      cardId: String(identity.cardId) + ":" + contextHash,
      activityId: identity.taskId
    });
  }

  function begin(parsed, identity, context, storage, options) {
    var persistence = root.AnkiTemplateAttemptPersistence;
    if (!persistence) return { ok: false, reason: "persistence_missing" };
    var hash = persistence.contextSignature(context);
    var key = storageKey(identity, hash);
    if (!key) return { ok: false, reason: "invalid_identity_or_context" };
    var attemptId = persistence.createAttemptId(options);
    if (!attemptId) return { ok: false, reason: "attempt_id_failed" };
    var created = createAttempt(parsed, {
      taskId: identity.taskId, attemptId: attemptId, contextSignature: hash
    }, options && options.random);
    if (!created.valid) return { ok: false, reason: "invalid_source", errors: created.errors };
    var cleared = persistence.remove(key, storage);
    if (!cleared.ok) return { ok: false, reason: cleared.reason, key: key };
    var saved = persistence.save(key, created.state, validateAttempt, storage);
    return {
      ok: saved.ok, reason: saved.ok ? null : saved.reason, key: key,
      contextSignature: hash, state: created.state, persisted: saved.ok
    };
  }

  function restore(identity, context, parsed, storage) {
    var persistence = root.AnkiTemplateAttemptPersistence;
    if (!persistence) return { ok: false, reason: "persistence_missing" };
    var hash = persistence.contextSignature(context);
    var key = storageKey(identity, hash);
    if (!key) return { ok: false, reason: "invalid_identity_or_context" };
    var loaded = persistence.load(key, {
      taskId: identity.taskId, contextSignature: hash, count: parsed.count
    }, validateAttempt, ["RANDOM_CLOZE_CONTEXT_MISMATCH", "RANDOM_CLOZE_TASK_MISMATCH"], storage);
    return Object.assign({ key: key, contextSignature: hash }, loaded);
  }

  function selectedHtml(parsed, index) {
    if (!parsed || !parsed.valid || typeof index !== "number" ||
        Math.floor(index) !== index || index < 0 || index >= parsed.count) return null;
    return parsed.renderedItems[index];
  }
  function warn(code, message, context) {
    var templateApi = root.AnkiTemplate;
    if (templateApi && typeof templateApi.reportDiagnostic === "function") {
      templateApi.reportDiagnostic("WARNING", code, message, context || {});
    } else if (root.console && typeof root.console.warn === "function") {
      root.console.warn("Anki Template Generator v4 [" + code + "]: " + message);
    }
  }
  function readConfig(host) {
    var raw = host.getAttribute("data-atg-v4-random-cloze-config");
    if (!raw) throw new Error("Randomized Cloze configuration is missing.");
    return JSON.parse(raw);
  }
  function readCarrier(host, selector) {
    var carrier = host.querySelector(selector);
    return carrier ? carrier.innerHTML : "";
  }
  function parseHost(host) {
    var config = readConfig(host);
    var parsed = parseData(
      config,
      readCarrier(host, "template[data-atg-v4-random-cloze-raw]"),
      readCarrier(host, "template[data-atg-v4-random-cloze-rendered]"),
      root.AnkiTemplateV4Content && root.AnkiTemplateV4Content.splitList
    );
    return { config: config, parsed: parsed };
  }
  function identityFor(host, config) {
    var card = host.querySelector("[data-atg-v4-random-cloze-card-id]");
    return { cardId: card ? card.textContent.trim() : "", taskId: config.id };
  }
  function mount(host, side) {
    if (host._atgV4RandomClozeMounted) return;
    host._atgV4RandomClozeMounted = true;
    var output = host.querySelector("[data-atg-v4-random-cloze-output]");
    if (!output) return;
    try {
      var data = parseHost(host);
      if (!data.parsed.valid) throw new Error(data.parsed.errors[0].message);
      var identity = identityFor(host, data.config);
      var context = {
        id: data.config.id, field: data.config.field,
        separator: data.config.separator, raw: data.parsed.rawItems
      };
      var selectedIndex;
      if (side === "front") {
        var started = begin(data.parsed, identity, context, null);
        selectedIndex = started.ok ? started.state.selectedIndex : 0;
        if (!started.ok) warn("RANDOM_CLOZE_PERSISTENCE_FAILED",
          "Randomized Cloze could not save its selection; using the first alternative on both sides.",
          { taskId: data.config.id, reason: started.reason });
      } else {
        var restored = restore(identity, context, data.parsed, null);
        selectedIndex = restored.ok ? restored.state.selectedIndex : 0;
        if (!restored.ok) warn("RANDOM_CLOZE_RESTORE_FAILED",
          "Saved Randomized Cloze selection is unavailable; using the first alternative.",
          { taskId: data.config.id, reason: restored.reason });
      }
      var markup = selectedHtml(data.parsed, selectedIndex);
      if (markup === null) throw new Error("Selected Cloze alternative is unavailable.");
      output.innerHTML = markup;
      host.setAttribute("data-atg-v4-random-cloze-selected", String(selectedIndex));
    } catch (error) {
      host.setAttribute("data-atg-v4-error", "true");
      output.textContent = error && error.message ? error.message : "Randomized Cloze could not be initialized.";
      warn("RANDOM_CLOZE_INITIALIZATION_FAILED", output.textContent, {});
    }
  }
  function initializeFront(scope) {
    var doc = scope || root.document;
    if (!doc || typeof doc.querySelectorAll !== "function") return;
    doc.querySelectorAll('[data-atg-v4-random-cloze][data-atg-v4-random-cloze-config*="random_one"]').forEach(function (host) {
      mount(host, "front");
    });
  }
  function initializeBack(scope) {
    var doc = scope || root.document;
    if (!doc || typeof doc.querySelectorAll !== "function") return;
    doc.querySelectorAll('[data-atg-v4-random-cloze][data-atg-v4-random-cloze-config*="restore"]').forEach(function (host) {
      mount(host, "back");
    });
  }

  api.parseData = parseData;
  api.createAttempt = createAttempt;
  api.validateAttempt = validateAttempt;
  api.storageKey = storageKey;
  api.begin = begin;
  api.restore = restore;
  api.selectedHtml = selectedHtml;
  api.initializeFront = initializeFront;
  api.initializeBack = initializeBack;
  if (root.document) {
    if (root.document.readyState === "loading" &&
        typeof root.document.addEventListener === "function") {
      root.document.addEventListener("DOMContentLoaded", function () {
        initializeFront(root.document); initializeBack(root.document);
      }, { once: true });
    } else {
      initializeFront(root.document); initializeBack(root.document);
    }
  }
})(typeof window !== "undefined" ? window : globalThis);
