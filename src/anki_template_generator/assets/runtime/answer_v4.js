/* Component Mode v4 Answer / Regex task runtime. */
(function (root) {
  "use strict";
  var api = root.AnkiTemplateV4Answer = root.AnkiTemplateV4Answer || {};
  var persistence = root.AnkiTemplateAttemptPersistence;
  if (!persistence) throw new Error("Shared attempt persistence runtime is required.");

  function object(value) { return Boolean(value) && typeof value === "object" && !Array.isArray(value); }
  function fail(code, message) { return { valid: false, errors: [{ code: code, message: message }] }; }

  function parseRegexPattern(value) {
    var source = String(value == null ? "" : value).trim();
    if (!source) throw new Error("Regex pattern is empty.");
    var flags = "";
    if (source.charAt(0) === "/") {
      var escaped = false, inClass = false, closing = -1;
      for (var i = 1; i < source.length; i += 1) {
        var ch = source.charAt(i);
        if (escaped) escaped = false;
        else if (ch === "\\") escaped = true;
        else if (ch === "[") inClass = true;
        else if (ch === "]") inClass = false;
        else if (ch === "/" && !inClass && closing < 0) closing = i;
      }
      if (closing < 0) throw new Error("Regex literal has no closing '/'.");
      flags = source.slice(closing + 1);
      source = source.slice(1, closing);
    }
    if (/[^imsu]/.test(flags)) throw new Error("Only regex flags i, m, s, and u are supported.");
    if (flags.split("").some(function (flag, index) { return flags.indexOf(flag) !== index; })) {
      throw new Error("Regex flags must not be repeated.");
    }
    return { source: source, flags: flags };
  }

  function matchesEntireInput(patternValue, answer) {
    var parsed = parseRegexPattern(patternValue);
    var expression = new RegExp(parsed.source, parsed.flags);
    var value = String(answer == null ? "" : answer);
    var match = expression.exec(value);
    return Boolean(match && match.index === 0 && match[0].length === value.length);
  }

  function parseData(config, rawPrompt, rawPattern, splitList) {
    if (!object(config) || typeof config.id !== "string" || !config.id) {
      return fail("ANSWER_CONFIG_INVALID", "Answer configuration is incomplete.");
    }
    var prompts = [];
    if (config.prompt) {
      if (typeof rawPrompt !== "string" || typeof config.prompt.separator !== "string" || !config.prompt.separator) {
        return fail("ANSWER_PROMPT_INVALID", "Prompt List source or separator is invalid.");
      }
      try { prompts = splitList(rawPrompt, config.prompt.separator); }
      catch (error) { return fail("ANSWER_PROMPT_PARSE_FAILED", error.message); }
      if (!prompts.length) return fail("ANSWER_PROMPT_EMPTY", "Prompt List has no records.");
    }
    if (typeof rawPattern !== "string" || !rawPattern.trim()) {
      return fail("ANSWER_PATTERN_EMPTY", "Regex pattern field is empty.");
    }
    return { valid: true, errors: [], prompts: prompts, pattern: rawPattern };
  }

  function createAttempt(parsed, metadata, random) {
    metadata = metadata || {};
    if (!parsed || parsed.valid !== true || typeof metadata.taskId !== "string" ||
        !metadata.taskId || typeof metadata.attemptId !== "string" || !metadata.attemptId ||
        typeof metadata.contextSignature !== "string" || !metadata.contextSignature) {
      return fail("ANSWER_ATTEMPT_SOURCE_INVALID", "Valid Answer data and attempt metadata are required.");
    }
    var count = parsed.prompts.length;
    var value = typeof random === "function" ? random() : Math.random();
    if (count && (!isFinite(value) || value < 0 || value >= 1)) {
      return fail("ANSWER_RANDOM_INVALID", "Random source must return a value in [0, 1).");
    }
    return {
      valid: true, errors: [],
      state: {
        schemaVersion: 1, taskId: metadata.taskId, attemptId: metadata.attemptId,
        contextSignature: metadata.contextSignature,
        promptIndex: count ? Math.floor(value * count) : -1,
        answer: ""
      }
    };
  }

  function validateAttempt(state, expected) {
    if (!object(state) || state.schemaVersion !== 1 ||
        typeof state.taskId !== "string" || typeof state.attemptId !== "string" ||
        typeof state.contextSignature !== "string" ||
        typeof state.promptIndex !== "number" || Math.floor(state.promptIndex) !== state.promptIndex ||
        typeof state.answer !== "string") {
      return fail("ANSWER_ATTEMPT_INVALID", "Stored Answer attempt has an invalid shape.");
    }
    if (expected && expected.taskId && state.taskId !== expected.taskId) {
      return fail("ANSWER_ATTEMPT_TASK_MISMATCH", "Stored attempt belongs to another task.");
    }
    if (expected && expected.contextSignature && state.contextSignature !== expected.contextSignature) {
      return fail("ANSWER_ATTEMPT_CONTEXT_MISMATCH", "Stored attempt belongs to different note data.");
    }
    if (expected && typeof expected.promptCount === "number" &&
        (expected.promptCount === 0 ? state.promptIndex !== -1 :
          state.promptIndex < 0 || state.promptIndex >= expected.promptCount)) {
      return fail("ANSWER_ATTEMPT_PROMPT_MISMATCH", "Stored prompt selection is outside the current List.");
    }
    return { valid: true, errors: [] };
  }

  function evaluateAttempt(state, parsed) {
    var checked = validateAttempt(state, { taskId: parsed.taskId, promptCount: parsed.prompts.length });
    if (!checked.valid) return checked;
    var status, message;
    if (!String(state.answer).trim()) {
      status = "unanswered"; message = "No answer was entered.";
    } else {
      try {
        status = matchesEntireInput(parsed.pattern, state.answer) ? "correct" : "incorrect";
        message = status === "correct" ? "Answer matches." : "Answer does not match.";
      } catch (error) {
        status = "invalid_pattern"; message = "The regular expression could not be evaluated.";
      }
    }
    return {
      valid: true, errors: [], status: status, message: message,
      promptIndex: state.promptIndex, answer: state.answer,
      prompt: state.promptIndex >= 0 ? parsed.prompts[state.promptIndex] : null
    };
  }

  function storageKey(identity, contextHash) {
    if (!object(identity) || (typeof identity.cardId !== "string" && typeof identity.cardId !== "number") ||
        String(identity.cardId) === "" || typeof identity.taskId !== "string" || !identity.taskId ||
        typeof contextHash !== "string" || !contextHash) return null;
    return persistence.storageKey("atg:answer:v4:", {
      cardId: String(identity.cardId) + ":" + contextHash, activityId: identity.taskId
    });
  }

  function begin(parsed, identity, context, storage, options) {
    var contextHash = persistence.contextSignature(context);
    var key = storageKey(identity, contextHash);
    if (!key) return { ok: false, reason: "invalid_identity_or_context" };
    var attemptId = persistence.createAttemptId(options);
    if (!attemptId) return { ok: false, reason: "attempt_id_failed" };
    var created = createAttempt(parsed, {
      taskId: identity.taskId, attemptId: attemptId, contextSignature: contextHash
    }, options && options.random);
    if (!created.valid) return { ok: false, reason: "invalid_source", errors: created.errors };
    var cleared = persistence.remove(key, storage);
    if (!cleared.ok) return { ok: false, reason: cleared.reason, key: key };
    var saved = persistence.save(key, created.state, validateAttempt, storage);
    return { ok: saved.ok, reason: saved.ok ? null : saved.reason, key: key,
      contextSignature: contextHash, state: created.state, persisted: saved.ok };
  }

  function restore(identity, context, parsed, storage) {
    var contextHash = persistence.contextSignature(context);
    var key = storageKey(identity, contextHash);
    if (!key) return { ok: false, reason: "invalid_identity_or_context" };
    var loaded = persistence.load(key, {
      taskId: identity.taskId, contextSignature: contextHash, promptCount: parsed.prompts.length
    }, validateAttempt, ["ANSWER_ATTEMPT_CONTEXT_MISMATCH", "ANSWER_ATTEMPT_TASK_MISMATCH"], storage);
    return Object.assign({ key: key, contextSignature: contextHash }, loaded);
  }

  function updateAnswer(state, answer) {
    if (typeof answer !== "string") return fail("ANSWER_VALUE_INVALID", "Answer must be text.");
    var next = JSON.parse(JSON.stringify(state));
    next.answer = answer;
    return { valid: true, errors: [], state: next };
  }

  function readCarrier(host, name) {
    if (name === "pattern") {
      var pattern = host.querySelector("[data-atg-v4-answer-pattern]");
      return pattern ? pattern.textContent : "";
    }
    var carrier = host.querySelector('template[data-atg-v4-answer-field="' + name + '"]');
    return carrier ? carrier.innerHTML : "";
  }

  function parseHost(host) {
    var config = JSON.parse(host.getAttribute("data-atg-v4-answer-config"));
    var promptRaw = config.prompt ? readCarrier(host, "prompt") : "";
    var patternRaw = readCarrier(host, "pattern");
    var parsed = parseData(config, promptRaw, patternRaw, root.AnkiTemplateV4Content.splitList);
    return { config: config, promptRaw: promptRaw, patternRaw: patternRaw, parsed: parsed };
  }

  function identityFor(host, config) {
    var node = host.querySelector("[data-atg-v4-answer-card-id]");
    return { cardId: node ? node.textContent.trim() : "", taskId: config.id };
  }

  function appendPrompt(mount, promptHtml) {
    if (promptHtml === null || promptHtml === undefined) return;
    var prompt = mount.ownerDocument.createElement("div");
    prompt.className = "atg-v4-answer__prompt";
    prompt.innerHTML = promptHtml;
    mount.appendChild(prompt);
  }

  function renderFront(host) {
    var mount = host.querySelector("[data-atg-v4-answer-mount]");
    var data = parseHost(host);
    if (!mount) return;
    if (!data.parsed.valid) { mount.textContent = data.parsed.errors[0].message; return; }
    var identity = identityFor(host, data.config);
    var context = { config: data.config, prompt: data.promptRaw, pattern: data.patternRaw };
    var started = begin(data.parsed, identity, context, null);
    var state = started.state;
    if (!state) {
      state = createAttempt(data.parsed, {
        taskId: data.config.id, attemptId: "volatile", contextSignature: "volatile"
      }, function () { return 0; }).state;
      var note = mount.ownerDocument.createElement("p");
      note.className = "atg-v4-answer__storage-warning";
      note.textContent = "Answer could not be saved; Back may not restore it.";
      mount.appendChild(note);
    }
    appendPrompt(mount, state.promptIndex >= 0 ? data.parsed.prompts[state.promptIndex] : null);
    var response = data.config.response || {};
    var showLabel = response.show_label === true;
    var responseLabel = response.label || "Your answer";
    var label = mount.ownerDocument.createElement("label");
    label.className = "atg-v4-answer__form";
    if (showLabel) {
      var caption = mount.ownerDocument.createElement("span");
      caption.className = "atg-v4-answer__caption";
      caption.textContent = responseLabel;
      label.appendChild(caption);
    }
    var input = mount.ownerDocument.createElement("input");
    input.className = "atg-v4-answer__input";
    input.type = "text"; input.autocomplete = "off"; input.autocapitalize = "off"; input.spellcheck = false;
    if (response.placeholder) input.setAttribute("placeholder", response.placeholder);
    input.setAttribute(
      "aria-label",
      showLabel ? responseLabel : (response.placeholder || "Answer")
    );
    input.addEventListener("input", function () {
      var updated = updateAnswer(state, input.value);
      if (!updated.valid) return;
      if (started.ok) {
        var saved = persistence.save(started.key, updated.state, validateAttempt, null);
        if (!saved.ok) warn("ANSWER_ATTEMPT_SAVE_FAILED", "The latest answer could not be saved.");
      }
      state = updated.state;
    });
    label.appendChild(input); mount.appendChild(label);
  }

  function renderBack(host) {
    var mount = host.querySelector("[data-atg-v4-answer-result-mount]");
    var data = parseHost(host);
    if (!mount) return;
    if (!data.parsed.valid) { mount.textContent = data.parsed.errors[0].message; return; }
    var identity = identityFor(host, data.config);
    var context = { config: data.config, prompt: data.promptRaw, pattern: data.patternRaw };
    var restored = restore(identity, context, data.parsed, null);
    if (!restored.ok) { mount.textContent = "Answer attempt is unavailable."; return; }
    var evaluated = evaluateAttempt(restored.state, {
      taskId: data.config.id, prompts: data.parsed.prompts, pattern: data.parsed.pattern
    });
    mount.innerHTML = "";
    appendPrompt(mount, evaluated.prompt);
    var submitted = mount.ownerDocument.createElement("p");
    submitted.className = "atg-v4-answer__submitted";
    submitted.textContent = evaluated.answer || "No answer entered";
    mount.appendChild(submitted);
    var feedback = mount.ownerDocument.createElement("p");
    feedback.className = "atg-v4-answer__feedback";
    feedback.setAttribute("data-state", evaluated.status);
    feedback.setAttribute("role", "status");
    feedback.setAttribute("aria-live", "polite");
    feedback.textContent = evaluated.message;
    mount.appendChild(feedback);
  }

  function mountAll(doc) {
    if (!doc || typeof doc.querySelectorAll !== "function") return;
    doc.querySelectorAll("[data-atg-v4-answer]").forEach(renderFront);
    doc.querySelectorAll("[data-atg-v4-answer-result]").forEach(renderBack);
  }

  api.parseRegexPattern = parseRegexPattern;
  api.matchesEntireInput = matchesEntireInput;
  api.parseData = parseData;
  api.createAttempt = createAttempt;
  api.validateAttempt = validateAttempt;
  api.evaluateAttempt = evaluateAttempt;
  api.updateAnswer = updateAnswer;
  api.begin = begin;
  api.restore = restore;
  api.mountAll = mountAll;
  if (root.document) mountAll(root.document);
})(typeof window !== "undefined" ? window : globalThis);
