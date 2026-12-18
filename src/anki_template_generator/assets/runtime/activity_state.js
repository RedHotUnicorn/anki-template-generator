/* Activity attempt state and persistence. UI-independent and isolated from other runtimes. */
(function (root) {
  "use strict";

  var api = root.AnkiTemplateActivityState = root.AnkiTemplateActivityState || {};
  var DIRECTIONS = ["source_to_target", "target_to_source"];

  function error(code, message) {
    return { valid: false, errors: [{ code: code, message: message }] };
  }

  function isObject(value) {
    return Boolean(value) && typeof value === "object" && !Array.isArray(value);
  }

  function hasOwn(value, key) {
    return Object.prototype.hasOwnProperty.call(value, key);
  }

  function copyItem(item) {
    var copy = {
      id: item.id,
      display: item.display,
      correctGroupIds: item.correctGroupIds.slice()
    };
    if (typeof item.rich === "string") copy.rich = item.rich;
    return copy;
  }

  function copyGroup(group) {
    var copy = {
      id: group.id,
      display: group.display,
      isDistractor: group.isDistractor === true
    };
    if (typeof group.rich === "string") copy.rich = group.rich;
    return copy;
  }

  function validateAttempt(state, expected) {
    expected = expected || {};
    if (!isObject(state) || state.schemaVersion !== 1) {
      return error("ACTIVITY_STATE_SCHEMA_INVALID", "Attempt state must use schemaVersion 1.");
    }
    if (typeof state.activityId !== "string" || !state.activityId ||
        typeof state.attemptId !== "string" || !state.attemptId ||
        typeof state.contextSignature !== "string" || !state.contextSignature) {
      return error("ACTIVITY_STATE_IDENTITY_INVALID", "Activity, attempt, and context signature are required.");
    }
    if (hasOwn(expected, "activityId") && state.activityId !== expected.activityId) {
      return error("ACTIVITY_STATE_ACTIVITY_MISMATCH", "Saved attempt belongs to a different Activity.");
    }
    if (hasOwn(expected, "contextSignature") &&
        state.contextSignature !== expected.contextSignature) {
      return error("ACTIVITY_STATE_CONTEXT_MISMATCH", "Saved attempt belongs to different source data or configuration.");
    }
    if (DIRECTIONS.indexOf(state.direction) === -1 ||
        !isObject(state.selection) ||
        ["all", "random", "balanced"].indexOf(state.selection.mode) === -1 ||
        !Number.isInteger(state.selection.count) || state.selection.count < 0 ||
        !Array.isArray(state.items) || !Array.isArray(state.groups) ||
        !isObject(state.answers)) {
      return error("ACTIVITY_STATE_SHAPE_INVALID", "Attempt state contains invalid direction, selection, items, groups, or answers.");
    }

    var itemIds = Object.create(null);
    var groupIds = Object.create(null);
    for (var g = 0; g < state.groups.length; g += 1) {
      var group = state.groups[g];
      if (!isObject(group) || typeof group.id !== "string" || !group.id ||
          typeof group.display !== "string" ||
          (hasOwn(group, "rich") && typeof group.rich !== "string") ||
          hasOwn(groupIds, "$" + group.id)) {
        return error("ACTIVITY_STATE_GROUP_INVALID", "Attempt contains an invalid or duplicate group.");
      }
      groupIds["$" + group.id] = true;
    }
    for (var i = 0; i < state.items.length; i += 1) {
      var item = state.items[i];
      if (!isObject(item) || typeof item.id !== "string" || !item.id ||
          typeof item.display !== "string" ||
          (hasOwn(item, "rich") && typeof item.rich !== "string") ||
          !Array.isArray(item.correctGroupIds) ||
          hasOwn(itemIds, "$" + item.id)) {
        return error("ACTIVITY_STATE_ITEM_INVALID", "Attempt contains an invalid or duplicate item.");
      }
      itemIds["$" + item.id] = true;
      for (var c = 0; c < item.correctGroupIds.length; c += 1) {
        if (typeof item.correctGroupIds[c] !== "string" ||
            !hasOwn(groupIds, "$" + item.correctGroupIds[c])) {
          return error("ACTIVITY_STATE_RELATION_INVALID", "An item's correct relation references an unknown group.");
        }
      }
    }
    var answerKeys = Object.keys(state.answers);
    for (var a = 0; a < answerKeys.length; a += 1) {
      var itemId = answerKeys[a];
      var assigned = state.answers[itemId];
      if (!hasOwn(itemIds, "$" + itemId) || !Array.isArray(assigned)) {
        return error("ACTIVITY_STATE_ANSWER_INVALID", "Answers must reference known items and contain group ID arrays.");
      }
      var seen = Object.create(null);
      for (var j = 0; j < assigned.length; j += 1) {
        var groupId = assigned[j];
        if (typeof groupId !== "string" || !hasOwn(groupIds, "$" + groupId) ||
            hasOwn(seen, "$" + groupId)) {
          return error("ACTIVITY_STATE_ANSWER_INVALID", "An answer contains an unknown or duplicate group.");
        }
        seen["$" + groupId] = true;
      }
    }
    if (state.selection.count !== state.items.length) {
      return error("ACTIVITY_STATE_SELECTION_COUNT_MISMATCH", "Selection count must match the saved item list.");
    }
    return { valid: true, errors: [] };
  }

  function createAttempt(selection, metadata) {
    metadata = metadata || {};
    if (!selection || selection.valid !== true ||
        !Array.isArray(selection.items) || !Array.isArray(selection.groups)) {
      return error("ACTIVITY_STATE_SELECTION_INVALID", "A valid Selection Engine result is required.");
    }
    if (typeof metadata.activityId !== "string" || !metadata.activityId ||
        typeof metadata.attemptId !== "string" || !metadata.attemptId ||
        typeof metadata.contextSignature !== "string" || !metadata.contextSignature) {
      return error("ACTIVITY_STATE_METADATA_INVALID", "activityId, attemptId, and contextSignature are required.");
    }
    if (DIRECTIONS.indexOf(selection.direction) === -1) {
      return error("ACTIVITY_STATE_DIRECTION_INVALID", "Selection result has an unsupported direction.");
    }
    var answers = Object.create(null);
    selection.items.forEach(function (item) { answers[item.id] = []; });
    var state = {
      schemaVersion: 1,
      activityId: metadata.activityId,
      attemptId: metadata.attemptId,
      contextSignature: metadata.contextSignature,
      direction: selection.direction,
      itemSide: selection.itemSide,
      groupSide: selection.groupSide,
      selection: { mode: selection.mode, count: selection.items.length },
      items: selection.items.map(copyItem),
      groups: selection.groups.map(copyGroup),
      answers: answers
    };
    var checked = validateAttempt(state);
    return checked.valid ? { valid: true, errors: [], state: state } : checked;
  }

  function setAnswer(state, itemId, groupIds) {
    var checked = validateAttempt(state);
    if (!checked.valid) return checked;
    if (typeof itemId !== "string" || !hasOwn(state.answers, itemId) ||
        !Array.isArray(groupIds)) {
      return error("ACTIVITY_STATE_ANSWER_INVALID", "Answer must target a saved item and provide an array of group IDs.");
    }
    var knownGroups = Object.create(null);
    state.groups.forEach(function (group) { knownGroups["$" + group.id] = true; });
    var nextIds = [];
    var seen = Object.create(null);
    for (var i = 0; i < groupIds.length; i += 1) {
      var id = groupIds[i];
      if (typeof id !== "string" || !hasOwn(knownGroups, "$" + id)) {
        return error("ACTIVITY_STATE_ANSWER_UNKNOWN_GROUP", "Answer references a group that is not part of this attempt.");
      }
      if (!hasOwn(seen, "$" + id)) {
        seen["$" + id] = true;
        nextIds.push(id);
      }
    }
    var next = JSON.parse(JSON.stringify(state));
    next.answers[itemId] = nextIds;
    return { valid: true, errors: [], state: next };
  }

  function evaluateAttempt(state) {
    var checked = validateAttempt(state);
    if (!checked.valid) return checked;

    var itemResults = state.items.map(function (item) {
      var selectedGroupIds = state.answers[item.id] || [];
      var correctGroupIds = item.correctGroupIds.slice();
      var selectedLookup = Object.create(null);
      var correctLookup = Object.create(null);
      selectedGroupIds.forEach(function (id) { selectedLookup["$" + id] = true; });
      correctGroupIds.forEach(function (id) { correctLookup["$" + id] = true; });

      var matchedGroupIds = correctGroupIds.filter(function (id) {
        return hasOwn(selectedLookup, "$" + id);
      });
      var missingGroupIds = correctGroupIds.filter(function (id) {
        return !hasOwn(selectedLookup, "$" + id);
      });
      var incorrectGroupIds = selectedGroupIds.filter(function (id) {
        return !hasOwn(correctLookup, "$" + id);
      });

      var status;
      if (selectedGroupIds.length === 0) {
        status = "unanswered";
      } else if (missingGroupIds.length === 0 && incorrectGroupIds.length === 0) {
        status = "correct";
      } else if (matchedGroupIds.length > 0 && incorrectGroupIds.length === 0) {
        status = "partial";
      } else {
        status = "incorrect";
      }

      return {
        itemId: item.id,
        status: status,
        selectedGroupIds: selectedGroupIds.slice(),
        correctGroupIds: correctGroupIds,
        matchedGroupIds: matchedGroupIds,
        missingGroupIds: missingGroupIds,
        incorrectGroupIds: incorrectGroupIds
      };
    });

    var summary = {
      totalItems: itemResults.length,
      answeredItems: 0,
      correctItems: 0,
      partialItems: 0,
      incorrectItems: 0,
      unansweredItems: 0,
      totalCorrectLinks: 0,
      matchedCorrectLinks: 0,
      missingCorrectLinks: 0,
      incorrectLinks: 0
    };

    itemResults.forEach(function (result) {
      if (result.status === "unanswered") summary.unansweredItems += 1;
      else summary.answeredItems += 1;
      if (result.status === "correct") summary.correctItems += 1;
      if (result.status === "partial") summary.partialItems += 1;
      if (result.status === "incorrect") summary.incorrectItems += 1;
      summary.totalCorrectLinks += result.correctGroupIds.length;
      summary.matchedCorrectLinks += result.matchedGroupIds.length;
      summary.missingCorrectLinks += result.missingGroupIds.length;
      summary.incorrectLinks += result.incorrectGroupIds.length;
    });

    return {
      valid: true,
      errors: [],
      allCorrect: itemResults.length > 0 && summary.correctItems === itemResults.length,
      summary: summary,
      items: itemResults
    };
  }

  function stableStringify(value) {
    if (Array.isArray(value)) {
      return "[" + value.map(stableStringify).join(",") + "]";
    }
    if (isObject(value)) {
      return "{" + Object.keys(value).sort().map(function (key) {
        return JSON.stringify(key) + ":" + stableStringify(value[key]);
      }).join(",") + "}";
    }
    return JSON.stringify(value);
  }

  // Synchronous 64-bit FNV-1a-style digest over UTF-16 code units.
  // Two 32-bit words avoid BigInt and Web Crypto in older Anki WebViews.
  function signature(value) {
    var source = stableStringify(value);
    var high = 0xcbf29ce4;
    var low = 0x84222325;
    for (var i = 0; i < source.length; i += 1) {
      low = (low ^ source.charCodeAt(i)) >>> 0;
      // 0x100000001b3 = 0x1b3 + 2^40; all intermediate products stay exact.
      var product = low * 435;
      var nextLow = product >>> 0;
      var carry = Math.floor(product / 4294967296);
      high = (high * 435 + low * 256 + carry) >>> 0;
      low = nextLow;
    }
    function hex32(word) {
      return ("00000000" + (word >>> 0).toString(16)).slice(-8);
    }
    return "fnv1a64-u16:" + hex32(high) + hex32(low);
  }

  function resolveStorage(storage) {
    if (storage) return storage;
    try { return root.localStorage || null; } catch (error) { return null; }
  }

  function save(key, state, storage) {
    if (typeof key !== "string" || !key) {
      return { ok: false, reason: "invalid_key" };
    }
    var checked = validateAttempt(state);
    if (!checked.valid) return { ok: false, reason: "invalid_state", errors: checked.errors };
    var target = resolveStorage(storage);
    if (!target || typeof target.setItem !== "function") {
      return { ok: false, reason: "unavailable" };
    }
    try {
      target.setItem(key, JSON.stringify(state));
      return { ok: true };
    } catch (error) {
      return { ok: false, reason: "write_failed" };
    }
  }

  function load(key, expected, storage) {
    if (typeof key !== "string" || !key) return { ok: false, reason: "invalid_key" };
    var target = resolveStorage(storage);
    if (!target || typeof target.getItem !== "function") {
      return { ok: false, reason: "unavailable" };
    }
    var raw;
    try { raw = target.getItem(key); } catch (error) {
      return { ok: false, reason: "read_failed" };
    }
    if (raw === null || raw === undefined) return { ok: false, reason: "missing" };
    var state;
    try { state = JSON.parse(raw); } catch (error) {
      return { ok: false, reason: "invalid_json" };
    }
    var checked = validateAttempt(state, expected);
    if (!checked.valid) {
      var code = checked.errors[0].code;
      return {
        ok: false,
        reason: code === "ACTIVITY_STATE_CONTEXT_MISMATCH" ||
          code === "ACTIVITY_STATE_ACTIVITY_MISMATCH" ? "context_mismatch" : "invalid_state",
        errors: checked.errors
      };
    }
    return { ok: true, state: state };
  }

  function remove(key, storage) {
    if (typeof key !== "string" || !key) return { ok: false, reason: "invalid_key" };
    var target = resolveStorage(storage);
    if (!target || typeof target.removeItem !== "function") {
      return { ok: false, reason: "unavailable" };
    }
    try {
      target.removeItem(key);
      return { ok: true };
    } catch (error) {
      return { ok: false, reason: "remove_failed" };
    }
  }


  function activityStorageKey(identity) {
    if (!isObject(identity) ||
        (typeof identity.cardId !== "string" && typeof identity.cardId !== "number") ||
        String(identity.cardId) === "" ||
        typeof identity.activityId !== "string" || !identity.activityId) {
      return null;
    }
    return "atg:activity:v1:" +
      encodeURIComponent(String(identity.cardId)) + ":" +
      encodeURIComponent(identity.activityId);
  }

  function createLifecycleAttemptId(options) {
    options = options || {};
    var timestamp = hasOwn(options, "now") ? options.now : Date.now();
    var randomValue = typeof options.random === "function"
      ? options.random() : Math.random();
    if (typeof timestamp !== "number" || !isFinite(timestamp) ||
        typeof randomValue !== "number" || !isFinite(randomValue) ||
        randomValue < 0 || randomValue >= 1) {
      return null;
    }
    return "attempt-" + Math.floor(timestamp).toString(36) + "-" +
      Math.floor(randomValue * 4294967296).toString(36);
  }

  function contextSignature(context) {
    if (context === undefined) return null;
    try {
      return signature(context);
    } catch (error) {
      return null;
    }
  }

  // Call on Front to create a fresh attempt and overwrite any older attempt
  // for this card/activity pair. Context must contain stable source/config inputs
  // (facts, dimensions, distractors, direction, selection options), not random output.
  // The returned key is used for later answer saves.
  function beginAttemptLifecycle(selection, identity, context, storage, idOptions) {
    var key = activityStorageKey(identity);
    var contextHash = contextSignature(context);
    if (!key) return { ok: false, reason: "invalid_identity" };
    if (!contextHash) return { ok: false, reason: "invalid_context" };

    var attemptId = createLifecycleAttemptId(idOptions);
    if (!attemptId) return { ok: false, reason: "attempt_id_failed" };

    var created = createAttempt(selection, {
      activityId: identity.activityId,
      attemptId: attemptId,
      contextSignature: contextHash
    });
    if (!created.valid) {
      return { ok: false, reason: "invalid_selection", errors: created.errors };
    }

    // Clear stale review state before writing this fresh Front attempt.
    var cleared = remove(key, storage);
    if (!cleared.ok) {
      return {
        ok: false,
        reason: cleared.reason,
        key: key,
        contextSignature: contextHash,
        state: created.state,
        persisted: false
      };
    }

    var persisted = save(key, created.state, storage);
    return {
      ok: persisted.ok,
      reason: persisted.ok ? null : persisted.reason,
      key: key,
      contextSignature: contextHash,
      state: created.state,
      persisted: persisted.ok
    };
  }

  // Call on Back to restore the exact Front attempt. Never create a new
  // selection here: missing or stale state is returned as an explicit failure.
  function restoreAttemptLifecycle(identity, context, storage) {
    var key = activityStorageKey(identity);
    var contextHash = contextSignature(context);
    if (!key) return { ok: false, reason: "invalid_identity" };
    if (!contextHash) return { ok: false, reason: "invalid_context" };

    var restored = load(key, {
      activityId: identity.activityId,
      contextSignature: contextHash
    }, storage);
    if (!restored.ok) {
      return {
        ok: false,
        reason: restored.reason,
        key: key,
        errors: restored.errors || []
      };
    }
    return { ok: true, key: key, state: restored.state };
  }

  api.create = createAttempt;
  api.validate = validateAttempt;
  api.setAnswer = setAnswer;
  api.evaluate = evaluateAttempt;
  api.signature = signature;
  api.save = save;
  api.load = load;
  api.remove = remove;
  api.storageKey = activityStorageKey;
  api.begin = beginAttemptLifecycle;
  api.restore = restoreAttemptLifecycle;
})(typeof window !== "undefined" ? window : globalThis);
