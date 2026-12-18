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
    return {
      id: item.id,
      display: item.display,
      correctGroupIds: item.correctGroupIds.slice()
    };
  }

  function copyGroup(group) {
    return { id: group.id, display: group.display, isDistractor: group.isDistractor === true };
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
          typeof group.display !== "string" || hasOwn(groupIds, "$" + group.id)) {
        return error("ACTIVITY_STATE_GROUP_INVALID", "Attempt contains an invalid or duplicate group.");
      }
      groupIds["$" + group.id] = true;
    }
    for (var i = 0; i < state.items.length; i += 1) {
      var item = state.items[i];
      if (!isObject(item) || typeof item.id !== "string" || !item.id ||
          typeof item.display !== "string" || !Array.isArray(item.correctGroupIds) ||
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

  function signature(value) {
    var source = stableStringify(value);
    var hash = 2166136261;
    for (var i = 0; i < source.length; i += 1) {
      hash ^= source.charCodeAt(i);
      hash = Math.imul(hash, 16777619);
    }
    return (hash >>> 0).toString(16).padStart(8, "0");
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

  api.create = createAttempt;
  api.validate = validateAttempt;
  api.setAnswer = setAnswer;
  api.signature = signature;
  api.save = save;
  api.load = load;
  api.remove = remove;
})(typeof window !== "undefined" ? window : globalThis);
