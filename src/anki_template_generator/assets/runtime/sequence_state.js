/* Sequence ordered-list answer state and guarded Front/Back persistence. */
(function (root) {
  "use strict";

  var api = root.AnkiTemplateSequenceState = root.AnkiTemplateSequenceState || {};

  function hasOwn(value, key) {
    return Object.prototype.hasOwnProperty.call(value, key);
  }

  function isObject(value) {
    return Boolean(value) && typeof value === "object" && !Array.isArray(value);
  }

  function error(code, message) {
    return { valid: false, errors: [{ code: code, message: message }] };
  }

  function copy(value) {
    return JSON.parse(JSON.stringify(value));
  }

  function validate(state, expected) {
    expected = expected || {};
    if (!isObject(state) || state.schemaVersion !== 1) {
      return error("SEQUENCE_STATE_SCHEMA_INVALID", "Sequence attempt state must use schemaVersion 1.");
    }
    if (typeof state.activityId !== "string" || !state.activityId ||
        typeof state.attemptId !== "string" || !state.attemptId ||
        typeof state.contextSignature !== "string" || !state.contextSignature) {
      return error("SEQUENCE_STATE_IDENTITY_INVALID", "Sequence activity, attempt, and context identity are required.");
    }
    if (hasOwn(expected, "activityId") && state.activityId !== expected.activityId) {
      return error("SEQUENCE_STATE_ACTIVITY_MISMATCH", "Saved attempt belongs to a different Sequence component.");
    }
    if (hasOwn(expected, "contextSignature") &&
        state.contextSignature !== expected.contextSignature) {
      return error("SEQUENCE_STATE_CONTEXT_MISMATCH", "Saved attempt belongs to different source data or configuration.");
    }
    if (!Array.isArray(state.items) || !state.items.length ||
        !Array.isArray(state.canonicalIds) || !Array.isArray(state.orderIds) ||
        state.items.length !== state.canonicalIds.length ||
        state.items.length !== state.orderIds.length ||
        !(state.selectedId === null || typeof state.selectedId === "string")) {
      return error("SEQUENCE_STATE_SHAPE_INVALID", "Sequence attempt must contain items, canonical order, submitted order, and a selected item.");
    }

    var itemMap = Object.create(null);
    var positionMap = Object.create(null);
    state.items.forEach(function (item) {
      if (!isObject(item) || typeof item.id !== "string" || !item.id ||
          typeof item.display !== "string" ||
          typeof item.position !== "number" || !isFinite(item.position) ||
          hasOwn(itemMap, "$" + item.id) ||
          hasOwn(positionMap, "$" + String(item.position))) {
        itemMap.$invalid = true;
        return;
      }
      itemMap["$" + item.id] = item;
      positionMap["$" + String(item.position)] = true;
    });
    if (itemMap.$invalid || Object.keys(itemMap).length !== state.items.length) {
      return error("SEQUENCE_STATE_ITEM_INVALID", "Sequence attempt contains an invalid item or duplicate ID/position.");
    }

    var expectedCanonical = state.items.slice().sort(function (left, right) {
      return left.position - right.position;
    }).map(function (item) { return item.id; });
    var canonicalSeen = Object.create(null);
    for (var c = 0; c < state.canonicalIds.length; c += 1) {
      var canonicalId = state.canonicalIds[c];
      if (typeof canonicalId !== "string" ||
          !hasOwn(itemMap, "$" + canonicalId) ||
          hasOwn(canonicalSeen, "$" + canonicalId) ||
          canonicalId !== expectedCanonical[c]) {
        return error("SEQUENCE_STATE_CANONICAL_INVALID", "Canonical order must contain every item once in numeric position order.");
      }
      canonicalSeen["$" + canonicalId] = true;
    }

    var orderSeen = Object.create(null);
    for (var i = 0; i < state.orderIds.length; i += 1) {
      var orderId = state.orderIds[i];
      if (typeof orderId !== "string" ||
          !hasOwn(itemMap, "$" + orderId) ||
          hasOwn(orderSeen, "$" + orderId)) {
        return error("SEQUENCE_STATE_ORDER_INVALID", "Submitted order must contain every item exactly once.");
      }
      orderSeen["$" + orderId] = true;
    }
    if (state.selectedId !== null && !hasOwn(itemMap, "$" + state.selectedId)) {
      return error("SEQUENCE_STATE_SELECTION_INVALID", "Selected item must belong to this attempt.");
    }
    return { valid: true, errors: [] };
  }

  function create(parsed, metadata, random) {
    metadata = metadata || {};
    if (!parsed || parsed.valid !== true ||
        !Array.isArray(parsed.items) || !Array.isArray(parsed.canonicalIds)) {
      return error("SEQUENCE_STATE_SOURCE_INVALID", "A valid parsed Sequence table is required.");
    }
    if (typeof metadata.activityId !== "string" || !metadata.activityId ||
        typeof metadata.attemptId !== "string" || !metadata.attemptId ||
        typeof metadata.contextSignature !== "string" || !metadata.contextSignature) {
      return error("SEQUENCE_STATE_METADATA_INVALID", "activityId, attemptId, and contextSignature are required.");
    }
    var orderIds = root.AnkiTemplateSequence.shuffleIds(
      parsed.items.map(function (item) { return item.id; }), random
    );
    var state = {
      schemaVersion: 1,
      activityId: metadata.activityId,
      attemptId: metadata.attemptId,
      contextSignature: metadata.contextSignature,
      items: parsed.items.map(function (item) {
        return {
          id: item.id,
          position: item.position,
          display: item.display
        };
      }),
      canonicalIds: parsed.canonicalIds.slice(),
      orderIds: orderIds,
      selectedId: orderIds.length ? orderIds[0] : null
    };
    var checked = validate(state);
    return checked.valid ? { valid: true, errors: [], state: state } : checked;
  }

  function select(state, itemId) {
    var checked = validate(state);
    if (!checked.valid) return checked;
    if (typeof itemId !== "string" ||
        state.orderIds.indexOf(itemId) === -1) {
      return error("SEQUENCE_STATE_SELECTION_INVALID", "Selected item is not part of this Sequence attempt.");
    }
    var next = copy(state);
    next.selectedId = itemId;
    return { valid: true, errors: [], state: next };
  }

  function moveTo(state, itemId, targetIndex) {
    var checked = validate(state);
    if (!checked.valid) return checked;
    if (typeof itemId !== "string" ||
        !Number.isInteger(targetIndex) ||
        targetIndex < 0 || targetIndex >= state.orderIds.length) {
      return error("SEQUENCE_STATE_MOVE_INVALID", "Move must target a known item and a valid list position.");
    }
    var currentIndex = state.orderIds.indexOf(itemId);
    if (currentIndex < 0) {
      return error("SEQUENCE_STATE_MOVE_INVALID", "Moved item is not part of this Sequence attempt.");
    }
    var next = copy(state);
    next.orderIds.splice(currentIndex, 1);
    next.orderIds.splice(targetIndex, 0, itemId);
    next.selectedId = itemId;
    return { valid: true, errors: [], state: next };
  }

  function evaluate(state) {
    var checked = validate(state);
    if (!checked.valid) return checked;
    var itemMap = Object.create(null);
    state.items.forEach(function (item) { itemMap["$" + item.id] = item; });
    var results = state.orderIds.map(function (submittedId, index) {
      var correctId = state.canonicalIds[index];
      var submitted = itemMap["$" + submittedId];
      var expected = itemMap["$" + correctId];
      return {
        position: index + 1,
        submittedId: submittedId,
        expectedId: correctId,
        submittedDisplay: submitted.display,
        expectedDisplay: expected.display,
        status: submittedId === correctId ? "correct" : "incorrect"
      };
    });
    var correctPositions = results.filter(function (item) {
      return item.status === "correct";
    }).length;
    return {
      valid: true,
      errors: [],
      allCorrect: results.length > 0 && correctPositions === results.length,
      summary: {
        totalPositions: results.length,
        correctPositions: correctPositions,
        incorrectPositions: results.length - correctPositions
      },
      positions: results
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

  function storageKey(identity) {
    if (!isObject(identity) ||
        (typeof identity.cardId !== "string" && typeof identity.cardId !== "number") ||
        String(identity.cardId) === "" ||
        typeof identity.activityId !== "string" || !identity.activityId) {
      return null;
    }
    return "atg:sequence:v1:" +
      encodeURIComponent(String(identity.cardId)) + ":" +
      encodeURIComponent(identity.activityId);
  }

  function save(key, state, storage) {
    if (typeof key !== "string" || !key) return { ok: false, reason: "invalid_key" };
    var checked = validate(state);
    if (!checked.valid) return { ok: false, reason: "invalid_state", errors: checked.errors };
    var target = resolveStorage(storage);
    if (!target || typeof target.setItem !== "function") return { ok: false, reason: "unavailable" };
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
    if (!target || typeof target.getItem !== "function") return { ok: false, reason: "unavailable" };
    var raw;
    try { raw = target.getItem(key); } catch (error) {
      return { ok: false, reason: "read_failed" };
    }
    if (raw === null || raw === undefined) return { ok: false, reason: "missing" };
    var state;
    try { state = JSON.parse(raw); } catch (error) {
      return { ok: false, reason: "invalid_json" };
    }
    var checked = validate(state, expected);
    if (!checked.valid) {
      var code = checked.errors[0].code;
      return {
        ok: false,
        reason: code === "SEQUENCE_STATE_CONTEXT_MISMATCH" ||
          code === "SEQUENCE_STATE_ACTIVITY_MISMATCH" ? "context_mismatch" : "invalid_state",
        errors: checked.errors
      };
    }
    return { ok: true, state: state };
  }

  function remove(key, storage) {
    if (typeof key !== "string" || !key) return { ok: false, reason: "invalid_key" };
    var target = resolveStorage(storage);
    if (!target || typeof target.removeItem !== "function") return { ok: false, reason: "unavailable" };
    try {
      target.removeItem(key);
      return { ok: true };
    } catch (error) {
      return { ok: false, reason: "remove_failed" };
    }
  }

  function createAttemptId(options) {
    options = options || {};
    var timestamp = hasOwn(options, "now") ? options.now : Date.now();
    var randomValue = typeof options.random === "function" ? options.random() : Math.random();
    if (typeof timestamp !== "number" || !isFinite(timestamp) ||
        typeof randomValue !== "number" || !isFinite(randomValue) ||
        randomValue < 0 || randomValue >= 1) return null;
    return "attempt-" + Math.floor(timestamp).toString(36) + "-" +
      Math.floor(randomValue * 4294967296).toString(36);
  }

  function begin(parsed, identity, context, storage, options) {
    var key = storageKey(identity);
    if (!key) return { ok: false, reason: "invalid_identity" };
    var contextHash;
    try { contextHash = signature(context); } catch (error) {
      return { ok: false, reason: "invalid_context" };
    }
    if (!contextHash) return { ok: false, reason: "invalid_context" };
    var attemptId = createAttemptId(options);
    if (!attemptId) return { ok: false, reason: "attempt_id_failed" };
    var created = create(parsed, {
      activityId: identity.activityId,
      attemptId: attemptId,
      contextSignature: contextHash
    }, options && options.random);
    if (!created.valid) return { ok: false, reason: "invalid_source", errors: created.errors };
    var cleared = remove(key, storage);
    if (!cleared.ok) return { ok: false, reason: cleared.reason, key: key, persisted: false };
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

  function restore(identity, context, storage) {
    var key = storageKey(identity);
    if (!key) return { ok: false, reason: "invalid_identity" };
    var contextHash;
    try { contextHash = signature(context); } catch (error) {
      return { ok: false, reason: "invalid_context" };
    }
    var restored = load(key, {
      activityId: identity.activityId,
      contextSignature: contextHash
    }, storage);
    if (!restored.ok) {
      return { ok: false, reason: restored.reason, key: key, errors: restored.errors || [] };
    }
    return { ok: true, key: key, state: restored.state };
  }

  api.validate = validate;
  api.create = create;
  api.select = select;
  api.moveTo = moveTo;
  api.evaluate = evaluate;
  api.signature = signature;
  api.storageKey = storageKey;
  api.save = save;
  api.load = load;
  api.remove = remove;
  api.begin = begin;
  api.restore = restore;
})(typeof window !== "undefined" ? window : globalThis);
