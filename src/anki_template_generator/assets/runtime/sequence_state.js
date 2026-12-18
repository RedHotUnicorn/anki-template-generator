/* Sequence ordered-list answer state and guarded Front/Back persistence. */
(function (root) {
  "use strict";

  var api = root.AnkiTemplateSequenceState = root.AnkiTemplateSequenceState || {};
  var persistence = root.AnkiTemplateAttemptPersistence;
  if (!persistence) throw new Error("Shared attempt persistence runtime is required.");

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

  function storageKey(identity) {
    return persistence.storageKey("atg:sequence:v1:", identity);
  }

  function save(key, state, storage) {
    return persistence.save(key, state, validate, storage);
  }

  function load(key, expected, storage) {
    return persistence.load(key, expected, validate, [
      "SEQUENCE_STATE_CONTEXT_MISMATCH",
      "SEQUENCE_STATE_ACTIVITY_MISMATCH"
    ], storage);
  }

  function remove(key, storage) {
    return persistence.remove(key, storage);
  }

  function begin(parsed, identity, context, storage, options) {
    var key = storageKey(identity);
    if (!key) return { ok: false, reason: "invalid_identity" };
    var contextHash = persistence.contextSignature(context);
    if (!contextHash) return { ok: false, reason: "invalid_context" };
    var attemptId = persistence.createAttemptId(options);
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
    var contextHash = persistence.contextSignature(context);
    if (!contextHash) return { ok: false, reason: "invalid_context" };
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
  api.signature = persistence.signature;
  api.storageKey = storageKey;
  api.save = save;
  api.load = load;
  api.remove = remove;
  api.begin = begin;
  api.restore = restore;
})(typeof window !== "undefined" ? window : globalThis);
