/* Shared attempt identity and guarded JSON persistence for Activity state modules. */
(function (root) {
  "use strict";

  var api = root.AnkiTemplateAttemptPersistence =
    root.AnkiTemplateAttemptPersistence || {};

  function isObject(value) {
    return Boolean(value) && typeof value === "object" && !Array.isArray(value);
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

  function contextSignature(context) {
    if (context === undefined) return null;
    try {
      return signature(context);
    } catch (error) {
      return null;
    }
  }

  function storageKey(prefix, identity) {
    if (typeof prefix !== "string" || !prefix || !isObject(identity) ||
        (typeof identity.cardId !== "string" && typeof identity.cardId !== "number") ||
        String(identity.cardId) === "" ||
        typeof identity.activityId !== "string" || !identity.activityId) {
      return null;
    }
    return prefix +
      encodeURIComponent(String(identity.cardId)) + ":" +
      encodeURIComponent(identity.activityId);
  }

  function createAttemptId(options) {
    options = options || {};
    var timestamp = Object.prototype.hasOwnProperty.call(options, "now")
      ? options.now : Date.now();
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

  function resolveStorage(storage) {
    if (storage) return storage;
    try { return root.localStorage || null; } catch (error) { return null; }
  }

  function save(key, state, validate, storage) {
    if (typeof key !== "string" || !key) {
      return { ok: false, reason: "invalid_key" };
    }
    var checked = validate(state);
    if (!checked.valid) {
      return { ok: false, reason: "invalid_state", errors: checked.errors };
    }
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

  function load(key, expected, validate, mismatchCodes, storage) {
    if (typeof key !== "string" || !key) {
      return { ok: false, reason: "invalid_key" };
    }
    var target = resolveStorage(storage);
    if (!target || typeof target.getItem !== "function") {
      return { ok: false, reason: "unavailable" };
    }
    var raw;
    try { raw = target.getItem(key); } catch (error) {
      return { ok: false, reason: "read_failed" };
    }
    if (raw === null || raw === undefined) {
      return { ok: false, reason: "missing" };
    }
    var state;
    try { state = JSON.parse(raw); } catch (error) {
      return { ok: false, reason: "invalid_json" };
    }
    var checked = validate(state, expected);
    if (!checked.valid) {
      var code = checked.errors[0].code;
      return {
        ok: false,
        reason: mismatchCodes.indexOf(code) !== -1 ? "context_mismatch" : "invalid_state",
        errors: checked.errors
      };
    }
    return { ok: true, state: state };
  }

  function remove(key, storage) {
    if (typeof key !== "string" || !key) {
      return { ok: false, reason: "invalid_key" };
    }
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

  api.signature = signature;
  api.contextSignature = contextSignature;
  api.storageKey = storageKey;
  api.createAttemptId = createAttemptId;
  api.save = save;
  api.load = load;
  api.remove = remove;
})(typeof window !== "undefined" ? window : globalThis);
