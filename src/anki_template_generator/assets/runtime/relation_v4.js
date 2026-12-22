/* Component Mode v4 Relation task runtime. */
(function (root) {
  "use strict";

  var api = root.AnkiTemplateV4Relation = root.AnkiTemplateV4Relation || {};
  var persistence = root.AnkiTemplateAttemptPersistence;
  if (!persistence) throw new Error("Shared attempt persistence runtime is required.");
  var DIRECTIONS = ["source_to_target", "target_to_source"];

  function hasOwn(value, key) {
    return Object.prototype.hasOwnProperty.call(value, key);
  }

  function isObject(value) {
    return Boolean(value) && typeof value === "object" && !Array.isArray(value);
  }

  function clone(value) {
    return JSON.parse(JSON.stringify(value));
  }

  function fail(code, message, field) {
    var error = { code: code, message: message };
    if (field) error.field = field;
    return { valid: false, errors: [error] };
  }

  function warn(code, message, context) {
    var templateApi = root.AnkiTemplate;
    if (templateApi && typeof templateApi.reportDiagnostic === "function") {
      templateApi.reportDiagnostic("WARNING", code, message, context || {});
    } else if (root.console && typeof root.console.warn === "function") {
      root.console.warn("Anki Template Generator v4 [" + code + "]: " + message);
    }
  }

  function parseTable(raw, descriptor, field) {
    var contentApi = root.AnkiTemplateV4Content;
    if (!contentApi || typeof contentApi.parseTable !== "function") {
      throw new Error("The v4 Content/Table parser must be loaded before Relation.");
    }
    return contentApi.parseTable(
      raw || "",
      descriptor.columns,
      descriptor.row_separator || "\n|",
      descriptor.column_separator || "~"
    );
  }

  function parsePool(rows, field) {
    var lookup = Object.create(null);
    var result = [];
    if (!Array.isArray(rows)) {
      throw new Error(field + " must parse to a Table.");
    }
    rows.forEach(function (row, index) {
      if (!isObject(row) ||
          typeof row.id !== "string" || !row.id ||
          typeof row.short !== "string" || !row.short.trim()) {
        throw new Error(field + " row " + (index + 1) +
          " requires a non-empty id and short value.");
      }
      var key = "$" + row.id;
      if (hasOwn(lookup, key)) {
        throw new Error(field + " contains duplicate ID " + JSON.stringify(row.id) + ".");
      }
      var item = { id: row.id, display: row.short };
      if (typeof row.rich === "string" && row.rich.trim()) item.rich = row.rich;
      lookup[key] = item;
      result.push(item);
    });
    return { rows: result, lookup: lookup };
  }

  function parseRelations(rows, sourceLookup, targetLookup, field) {
    if (!Array.isArray(rows) || !rows.length) {
      throw new Error(field + " must contain at least one relation pair.");
    }
    var seen = Object.create(null);
    var result = [];
    rows.forEach(function (row, index) {
      if (!isObject(row) ||
          typeof row.source_id !== "string" || !row.source_id ||
          typeof row.target_id !== "string" || !row.target_id) {
        throw new Error(field + " row " + (index + 1) +
          " requires non-empty source_id and target_id values.");
      }
      var sourceKey = "$" + row.source_id;
      var targetKey = "$" + row.target_id;
      if (!hasOwn(sourceLookup, sourceKey)) {
        throw new Error(field + " row " + (index + 1) +
          " references unknown Source ID " + JSON.stringify(row.source_id) + ".");
      }
      if (!hasOwn(targetLookup, targetKey)) {
        throw new Error(field + " row " + (index + 1) +
          " references unknown Target ID " + JSON.stringify(row.target_id) + ".");
      }
      var pair = [row.source_id, row.target_id];
      var pairKey = JSON.stringify(pair);
      if (hasOwn(seen, pairKey)) {
        throw new Error(field + " contains duplicate relation " + pairKey + ".");
      }
      seen[pairKey] = true;
      result.push(pair);
    });
    return result;
  }

  function parseDistractors(raw, descriptor, poolLookup, field) {
    if (!descriptor) return [];
    var rows = parseTable(raw, descriptor, field);
    var seen = Object.create(null);
    var result = [];
    rows.forEach(function (row, index) {
      if (!isObject(row) || typeof row.id !== "string" || !row.id) {
        throw new Error(field + " row " + (index + 1) +
          " must contain one non-empty ID.");
      }
      var key = "$" + row.id;
      if (!hasOwn(poolLookup, key)) {
        throw new Error(field + " ID " + JSON.stringify(row.id) +
          " cannot be resolved in its pool.");
      }
      if (!hasOwn(seen, key)) {
        seen[key] = true;
        result.push(row.id);
      }
    });
    return result;
  }

  function parseData(config, rawFields) {
    if (!isObject(config) || !isObject(rawFields)) {
      return fail("RELATION_INPUT_INVALID", "Relation configuration and field values must be objects.");
    }
    if (typeof config.id !== "string" || !config.id) {
      return fail("RELATION_ID_INVALID", "Relation task ID is missing.");
    }
    if (DIRECTIONS.indexOf(config.direction) === -1) {
      return fail("RELATION_DIRECTION_INVALID", "Relation direction is not supported.");
    }

    try {
      var sourceField = config.source_pool.field;
      var targetField = config.target_pool.field;
      var relationsField = config.expected_relations.field;
      var sourcePool = parsePool(
        parseTable(rawFields.source_pool, config.source_pool, sourceField),
        sourceField
      );
      var targetPool = parsePool(
        parseTable(rawFields.target_pool, config.target_pool, targetField),
        targetField
      );
      var relations = parseRelations(
        parseTable(rawFields.expected_relations, config.expected_relations, relationsField),
        sourcePool.lookup,
        targetPool.lookup,
        relationsField
      );

      var distractorConfig = config.distractors || {};
      var sourceDistractors = parseDistractors(
        rawFields.distractors_source,
        distractorConfig.source,
        sourcePool.lookup,
        distractorConfig.source ? distractorConfig.source.field : "source distractors"
      );
      var targetDistractors = parseDistractors(
        rawFields.distractors_target,
        distractorConfig.target,
        targetPool.lookup,
        distractorConfig.target ? distractorConfig.target.field : "target distractors"
      );

      return {
        valid: true,
        errors: [],
        sourcePool: sourcePool.rows,
        targetPool: targetPool.rows,
        sourceLookup: sourcePool.lookup,
        targetLookup: targetPool.lookup,
        expectedPairs: relations,
        sourceDistractors: sourceDistractors,
        targetDistractors: targetDistractors
      };
    } catch (error) {
      return fail("RELATION_DATA_INVALID", error.message);
    }
  }

  function appendUnique(values, seen, value) {
    var key = "$" + value;
    if (hasOwn(seen, key)) return;
    seen[key] = true;
    values.push(value);
  }

  function buildModel(data, direction) {
    if (!data || data.valid !== true ||
        !Array.isArray(data.expectedPairs) ||
        !Array.isArray(data.sourcePool) ||
        !Array.isArray(data.targetPool)) {
      return fail("RELATION_DATA_INVALID", "Relation model requires successfully parsed pool and relation data.");
    }
    if (DIRECTIONS.indexOf(direction) === -1) {
      return fail("RELATION_DIRECTION_INVALID", "Relation direction must be source_to_target or target_to_source.");
    }

    var reverse = direction === "target_to_source";
    var itemPool = reverse ? data.targetLookup : data.sourceLookup;
    var groupPool = reverse ? data.sourceLookup : data.targetLookup;
    var itemIds = [];
    var groupIds = [];
    var itemSeen = Object.create(null);
    var groupSeen = Object.create(null);

    data.expectedPairs.forEach(function (pair) {
      appendUnique(itemIds, itemSeen, reverse ? pair[1] : pair[0]);
      appendUnique(groupIds, groupSeen, reverse ? pair[0] : pair[1]);
    });

    var extraIds = reverse ? data.sourceDistractors : data.targetDistractors;
    extraIds.forEach(function (id) {
      appendUnique(groupIds, groupSeen, id);
    });

    var items = itemIds.map(function (id) {
      return clone(itemPool["$" + id]);
    });
    var groups = groupIds.map(function (id) {
      var group = clone(groupPool["$" + id]);
      group.isDistractor = extraIds.indexOf(id) !== -1 &&
        data.expectedPairs.every(function (pair) {
          return (reverse ? pair[0] : pair[1]) !== id;
        });
      return group;
    });

    return {
      valid: true,
      errors: [],
      direction: direction,
      itemSide: reverse ? "target" : "source",
      groupSide: reverse ? "source" : "target",
      items: items,
      groups: groups,
      expectedPairs: data.expectedPairs.map(function (pair) {
        return pair.slice();
      })
    };
  }

  function storageKey(identity, contextSignature) {
    if (!isObject(identity) ||
        typeof identity.taskId !== "string" || !identity.taskId ||
        typeof contextSignature !== "string" || !contextSignature) {
      return null;
    }
    var scope = typeof identity.scope === "string" && identity.scope
      ? identity.scope : "default";
    return persistence.storageKey("atg:relation:v4:", {
      cardId: scope + ":" + contextSignature,
      activityId: identity.taskId
    });
  }

  function validateAttempt(state, expected) {
    expected = expected || {};
    if (!isObject(state) || state.schemaVersion !== 1) {
      return fail("RELATION_ATTEMPT_SCHEMA_INVALID", "Attempt state must use schemaVersion 1.");
    }
    if (typeof state.taskId !== "string" || !state.taskId ||
        typeof state.attemptId !== "string" || !state.attemptId ||
        typeof state.contextSignature !== "string" || !state.contextSignature) {
      return fail("RELATION_ATTEMPT_IDENTITY_INVALID", "Task, attempt, and context identity are required.");
    }
    if (hasOwn(expected, "taskId") && state.taskId !== expected.taskId) {
      return fail("RELATION_ATTEMPT_TASK_MISMATCH", "Saved attempt belongs to a different Relation task.");
    }
    if (hasOwn(expected, "contextSignature") &&
        state.contextSignature !== expected.contextSignature) {
      return fail("RELATION_ATTEMPT_CONTEXT_MISMATCH", "Saved attempt belongs to different Relation data.");
    }
    if (DIRECTIONS.indexOf(state.direction) === -1 ||
        !Array.isArray(state.items) || !Array.isArray(state.groups) ||
        !Array.isArray(state.pairs)) {
      return fail("RELATION_ATTEMPT_SHAPE_INVALID", "Attempt direction, items, groups, or pairs are invalid.");
    }

    var itemIds = Object.create(null);
    var groupIds = Object.create(null);
    var itemsValid = state.items.every(function (item) {
      if (!isObject(item) || typeof item.id !== "string" || !item.id ||
          typeof item.display !== "string" ||
          (hasOwn(item, "rich") && typeof item.rich !== "string") ||
          hasOwn(itemIds, "$" + item.id)) return false;
      itemIds["$" + item.id] = true;
      return true;
    });
    var groupsValid = state.groups.every(function (group) {
      if (!isObject(group) || typeof group.id !== "string" || !group.id ||
          typeof group.display !== "string" ||
          (hasOwn(group, "rich") && typeof group.rich !== "string") ||
          (hasOwn(group, "isDistractor") && typeof group.isDistractor !== "boolean") ||
          hasOwn(groupIds, "$" + group.id)) return false;
      groupIds["$" + group.id] = true;
      return true;
    });
    if (!itemsValid || !groupsValid) {
      return fail("RELATION_ATTEMPT_POOL_INVALID", "Attempt contains invalid or duplicate prompt/option records.");
    }

    var pairSeen = Object.create(null);
    for (var index = 0; index < state.pairs.length; index += 1) {
      var pair = state.pairs[index];
      if (!Array.isArray(pair) || pair.length !== 2 ||
          typeof pair[0] !== "string" || typeof pair[1] !== "string") {
        return fail("RELATION_ATTEMPT_PAIR_INVALID", "Attempt contains an invalid pair.");
      }
      var itemId = state.direction === "source_to_target" ? pair[0] : pair[1];
      var groupId = state.direction === "source_to_target" ? pair[1] : pair[0];
      if (!hasOwn(itemIds, "$" + itemId) || !hasOwn(groupIds, "$" + groupId)) {
        return fail("RELATION_ATTEMPT_PAIR_UNKNOWN", "Attempt pair references an unknown Source or Target ID.");
      }
      var pairKey = JSON.stringify(pair);
      if (hasOwn(pairSeen, pairKey)) {
        return fail("RELATION_ATTEMPT_PAIR_DUPLICATE", "Attempt contains a duplicate selected pair.");
      }
      pairSeen[pairKey] = true;
    }
    return { valid: true, errors: [] };
  }

  function createAttempt(model, metadata) {
    metadata = metadata || {};
    if (!model || model.valid !== true ||
        !Array.isArray(model.items) || !model.items.length ||
        !Array.isArray(model.groups)) {
      return fail("RELATION_ATTEMPT_MODEL_INVALID", "A valid Relation model with at least one prompt is required.");
    }
    if (typeof metadata.taskId !== "string" || !metadata.taskId ||
        typeof metadata.attemptId !== "string" || !metadata.attemptId ||
        typeof metadata.contextSignature !== "string" || !metadata.contextSignature) {
      return fail("RELATION_ATTEMPT_METADATA_INVALID", "taskId, attemptId, and contextSignature are required.");
    }

    var state = {
      schemaVersion: 1,
      taskId: metadata.taskId,
      attemptId: metadata.attemptId,
      contextSignature: metadata.contextSignature,
      direction: model.direction,
      items: model.items.map(function (item) {
        var copy = { id: item.id, display: item.display };
        if (typeof item.rich === "string") copy.rich = item.rich;
        return copy;
      }),
      groups: model.groups.map(function (group) {
        var copy = {
          id: group.id,
          display: group.display,
          isDistractor: group.isDistractor === true
        };
        if (typeof group.rich === "string") copy.rich = group.rich;
        return copy;
      }),
      pairs: []
    };
    var checked = validateAttempt(state);
    return checked.valid
      ? { valid: true, errors: [], state: state }
      : checked;
  }

  function togglePair(state, itemId, groupId) {
    var checked = validateAttempt(state);
    if (!checked.valid) return checked;
    if (typeof itemId !== "string" || typeof groupId !== "string" ||
        !state.items.some(function (item) { return item.id === itemId; }) ||
        !state.groups.some(function (group) { return group.id === groupId; })) {
      return fail("RELATION_TOGGLE_UNKNOWN_ID", "Selection must reference a known prompt and option.");
    }

    var pair = state.direction === "source_to_target"
      ? [itemId, groupId]
      : [groupId, itemId];
    var pairKey = JSON.stringify(pair);
    var next = clone(state);
    var index = next.pairs.findIndex(function (entry) {
      return JSON.stringify(entry) === pairKey;
    });
    if (index === -1) next.pairs.push(pair);
    else next.pairs.splice(index, 1);
    return { valid: true, errors: [], state: next };
  }

  function selectedGroupIds(state, itemId) {
    if (!state || !Array.isArray(state.pairs)) return [];
    return state.pairs.reduce(function (ids, pair) {
      var matches = state.direction === "source_to_target"
        ? pair[0] === itemId : pair[1] === itemId;
      var groupId = state.direction === "source_to_target" ? pair[1] : pair[0];
      if (matches && ids.indexOf(groupId) === -1) ids.push(groupId);
      return ids;
    }, []);
  }

  function evaluateAttempt(state, expectedPairs) {
    var checked = validateAttempt(state);
    if (!checked.valid) return checked;
    if (!Array.isArray(expectedPairs)) {
      return fail("RELATION_EXPECTED_INVALID", "Expected relations must be an array of ID pairs.");
    }

    var expectedSeen = Object.create(null);
    var expected = [];
    for (var index = 0; index < expectedPairs.length; index += 1) {
      var pair = expectedPairs[index];
      if (!Array.isArray(pair) || pair.length !== 2 ||
          typeof pair[0] !== "string" || typeof pair[1] !== "string") {
        return fail("RELATION_EXPECTED_PAIR_INVALID", "Expected relations contain an invalid pair.");
      }
      var itemId = state.direction === "source_to_target" ? pair[0] : pair[1];
      var groupId = state.direction === "source_to_target" ? pair[1] : pair[0];
      var knownItems = state.items.some(function (item) { return item.id === itemId; });
      var knownGroups = state.groups.some(function (group) { return group.id === groupId; });
      if (!knownItems || !knownGroups) {
        return fail("RELATION_EXPECTED_PAIR_UNKNOWN", "Expected relation references a prompt or option outside this attempt.");
      }
      var key = JSON.stringify(pair);
      if (hasOwn(expectedSeen, key)) {
        return fail("RELATION_EXPECTED_PAIR_DUPLICATE", "Expected relations contain a duplicate pair.");
      }
      expectedSeen[key] = true;
      expected.push(pair.slice());
    }

    var selectedSeen = Object.create(null);
    state.pairs.forEach(function (pair) {
      selectedSeen[JSON.stringify(pair)] = true;
    });
    var matchedPairs = expected.filter(function (pair) {
      return hasOwn(selectedSeen, JSON.stringify(pair));
    });
    var missingPairs = expected.filter(function (pair) {
      return !hasOwn(selectedSeen, JSON.stringify(pair));
    });
    var extraPairs = state.pairs.filter(function (pair) {
      return !hasOwn(expectedSeen, JSON.stringify(pair));
    });

    var reverse = state.direction === "target_to_source";
    var itemResults = state.items.map(function (item) {
      var itemId = item.id;
      var correctGroupIds = expected.reduce(function (ids, pair) {
        var promptId = reverse ? pair[1] : pair[0];
        var optionId = reverse ? pair[0] : pair[1];
        if (promptId === itemId && ids.indexOf(optionId) === -1) ids.push(optionId);
        return ids;
      }, []);
      var selectedIds = selectedGroupIds(state, itemId);
      var correctLookup = Object.create(null);
      var selectedLookup = Object.create(null);
      correctGroupIds.forEach(function (id) { correctLookup["$" + id] = true; });
      selectedIds.forEach(function (id) { selectedLookup["$" + id] = true; });

      var matched = correctGroupIds.filter(function (id) {
        return hasOwn(selectedLookup, "$" + id);
      });
      var missing = correctGroupIds.filter(function (id) {
        return !hasOwn(selectedLookup, "$" + id);
      });
      var incorrect = selectedIds.filter(function (id) {
        return !hasOwn(correctLookup, "$" + id);
      });

      var status;
      if (!selectedIds.length) status = "unanswered";
      else if (!missing.length && !incorrect.length) status = "correct";
      else if (matched.length > 0 && incorrect.length === 0) status = "partial";
      else status = "incorrect";

      return {
        itemId: itemId,
        status: status,
        selectedGroupIds: selectedIds,
        correctGroupIds: correctGroupIds,
        matchedGroupIds: matched,
        missingGroupIds: missing,
        incorrectGroupIds: incorrect
      };
    });

    var summary = {
      totalItems: itemResults.length,
      correctItems: 0,
      partialItems: 0,
      incorrectItems: 0,
      unansweredItems: 0,
      totalCorrectLinks: expected.length,
      matchedCorrectLinks: matchedPairs.length,
      missingCorrectLinks: missingPairs.length,
      incorrectLinks: extraPairs.length
    };
    itemResults.forEach(function (result) {
      if (result.status === "correct") summary.correctItems += 1;
      else if (result.status === "partial") summary.partialItems += 1;
      else if (result.status === "incorrect") summary.incorrectItems += 1;
      else summary.unansweredItems += 1;
    });

    return {
      valid: true,
      errors: [],
      allCorrect: missingPairs.length === 0 && extraPairs.length === 0,
      summary: summary,
      matchedPairs: matchedPairs,
      missingPairs: missingPairs,
      extraPairs: extraPairs,
      items: itemResults
    };
  }

  function save(key, state, storage) {
    return persistence.save(key, state, validateAttempt, storage);
  }

  function load(key, expected, storage) {
    return persistence.load(
      key,
      expected,
      validateAttempt,
      ["RELATION_ATTEMPT_CONTEXT_MISMATCH", "RELATION_ATTEMPT_TASK_MISMATCH"],
      storage
    );
  }

  function begin(model, identity, context, storage, idOptions) {
    identity = identity || {};
    var contextHash = persistence.contextSignature(context);
    if (!contextHash) return { ok: false, reason: "invalid_context" };
    var key = storageKey(identity, contextHash);
    if (!key) return { ok: false, reason: "invalid_identity" };
    var attemptId = persistence.createAttemptId(idOptions);
    if (!attemptId) return { ok: false, reason: "attempt_id_failed" };

    var created = createAttempt(model, {
      taskId: identity.taskId,
      attemptId: attemptId,
      contextSignature: contextHash
    });
    if (!created.valid) {
      return { ok: false, reason: "invalid_model", errors: created.errors };
    }
    var saved = save(key, created.state, storage);
    return {
      ok: saved.ok,
      reason: saved.ok ? null : saved.reason,
      key: key,
      contextSignature: contextHash,
      state: created.state,
      persisted: saved.ok
    };
  }

  function restore(identity, context, storage) {
    identity = identity || {};
    var contextHash = persistence.contextSignature(context);
    if (!contextHash) return { ok: false, reason: "invalid_context" };
    var key = storageKey(identity, contextHash);
    if (!key) return { ok: false, reason: "invalid_identity" };
    var loaded = load(key, {
      taskId: identity.taskId,
      contextSignature: contextHash
    }, storage);
    if (!loaded.ok) {
      return {
        ok: false,
        reason: loaded.reason,
        key: key,
        errors: loaded.errors || []
      };
    }
    return { ok: true, key: key, state: loaded.state };
  }

  function createController(state, key, storage, onChange) {
    var checked = validateAttempt(state);
    if (!checked.valid) return { valid: false, errors: checked.errors };
    var current = clone(state);
    var itemIndex = 0;
    var groupIndex = 0;
    var view = "edit";

    function notify() {
      if (typeof onChange === "function") onChange(current, itemIndex, view);
    }

    function persist(next) {
      var result = save(key, next, storage);
      if (!result.ok) warn("RELATION_ATTEMPT_SAVE_FAILED",
        "The current Relation selection could not be saved for Back.", { reason: result.reason });
      current = next;
      notify();
      return result;
    }

    function moveQuestion(delta) {
      if (view !== "edit" || (delta !== -1 && delta !== 1) || !current.items.length) return false;
      var next = itemIndex + delta;
      if (next < 0 || next >= current.items.length) return false;
      itemIndex = next;
      groupIndex = Math.min(groupIndex, Math.max(current.groups.length - 1, 0));
      notify();
      return true;
    }

    function moveGroup(delta) {
      if (view !== "edit" || (delta !== -1 && delta !== 1) || !current.groups.length) return false;
      var next = groupIndex + delta;
      if (next < 0 || next >= current.groups.length) return false;
      groupIndex = next;
      notify();
      return true;
    }

    function toggleGroup(groupId) {
      var item = current.items[itemIndex];
      var nextGroupIndex = current.groups.findIndex(function (group) {
        return group.id === groupId;
      });
      if (!item || nextGroupIndex === -1) return false;
      groupIndex = nextGroupIndex;
      var changed = togglePair(current, item.id, groupId);
      if (!changed.valid) {
        warn(changed.errors[0].code, changed.errors[0].message);
        return false;
      }
      persist(changed.state);
      return true;
    }

    function toggleFocusedGroup() {
      var group = current.groups[groupIndex];
      return group ? toggleGroup(group.id) : false;
    }

    function toggleOverview() {
      view = view === "edit" ? "overview" : "edit";
      notify();
      return view;
    }

    function selectQuestion(index) {
      if (!Number.isInteger(index) || index < 0 || index >= current.items.length) {
        return false;
      }
      itemIndex = index;
      groupIndex = 0;
      view = "edit";
      notify();
      return true;
    }

    return {
      valid: true,
      moveQuestion: moveQuestion,
      moveGroup: moveGroup,
      toggleGroup: toggleGroup,
      toggleFocusedGroup: toggleFocusedGroup,
      toggleOverview: toggleOverview,
      selectQuestion: selectQuestion,
      getState: function () { return clone(current); },
      getQuestion: function () { return current.items[itemIndex] || null; },
      getQuestionIndex: function () { return itemIndex; },
      getGroupIndex: function () { return groupIndex; },
      getView: function () { return view; },
      getSelectedGroupIds: function (item) {
        var question = item || current.items[itemIndex];
        return question ? selectedGroupIds(current, question.id) : [];
      }
    };
  }

  function makeElement(doc, tag, className, text) {
    var element = doc.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined && text !== null) element.textContent = text;
    return element;
  }

  function makeButton(doc, label, className, disabled, handler) {
    var button = makeElement(doc, "button", className, label);
    button.type = "button";
    button.disabled = Boolean(disabled);
    button.addEventListener("click", handler);
    return button;
  }

  function clear(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function appendPresentation(parent, entry) {
    var doc = parent.ownerDocument;
    var display = entry && typeof entry.display === "string" ? entry.display : "";
    var wrapper = makeElement(doc, "span", "atg-v4-relation__presentation");
    if (entry && typeof entry.rich === "string" && entry.rich.trim()) {
      wrapper.className += " atg-v4-relation__presentation--rich";
      wrapper.innerHTML = entry.rich;
      wrapper.setAttribute("aria-label", display);
    } else {
      wrapper.className += " atg-v4-relation__presentation--text";
      wrapper.textContent = display;
    }
    parent.appendChild(wrapper);
    return wrapper;
  }

  function showMessage(mount, title, detail) {
    clear(mount);
    var panel = makeElement(mount.ownerDocument, "section", "atg-v4-relation__message");
    panel.appendChild(makeElement(mount.ownerDocument, "h3", "", title));
    if (detail) panel.appendChild(makeElement(mount.ownerDocument, "p", "", detail));
    mount.appendChild(panel);
  }

  function findGroup(groups, groupId) {
    for (var index = 0; index < groups.length; index += 1) {
      if (groups[index].id === groupId) return groups[index];
    }
    return { id: groupId, display: groupId };
  }

  function renderOverview(controller, mount, config) {
    clear(mount);
    var doc = mount.ownerDocument;
    var state = controller.getState();
    var heading = makeElement(doc, "header", "atg-v4-relation__overview-header");
    heading.appendChild(makeElement(doc, "h2", "atg-v4-relation__title", "Overview"));
    heading.appendChild(makeButton(
      doc, "Back to editing", "atg-v4-relation__overview-back", false,
      function () { controller.toggleOverview(); }
    ));
    mount.appendChild(heading);

    var list = makeElement(doc, "div", "atg-v4-relation__overview-list");
    state.items.forEach(function (item, index) {
      var current = index === controller.getQuestionIndex();
      var row = makeButton(
        doc, "", "atg-v4-relation__overview-row" + (current ? " is-current" : ""), false,
        function () { controller.selectQuestion(index); }
      );
      row.setAttribute("aria-current", current ? "true" : "false");
      var prompt = makeElement(doc, "span", "atg-v4-relation__overview-prompt");
      prompt.appendChild(makeElement(
        doc, "span", "atg-v4-relation__overview-index", String(index + 1)
      ));
      appendPresentation(prompt, item);
      row.appendChild(prompt);

      var selected = controller.getSelectedGroupIds(item);
      var answers = makeElement(doc, "span", "atg-v4-relation__overview-answers");
      selected.forEach(function (id) {
        var answer = makeElement(doc, "span", "atg-v4-relation__overview-answer");
        answer.appendChild(makeElement(doc, "span", "atg-v4-relation__marker", "↳"));
        appendPresentation(answer, findGroup(state.groups, id));
        answers.appendChild(answer);
      });
      if (!selected.length) {
        answers.appendChild(makeElement(
          doc, "span", "atg-v4-relation__overview-empty", "No selection"
        ));
      }
      row.appendChild(answers);
      list.appendChild(row);
    });
    mount.appendChild(list);
    mount.setAttribute("data-atg-v4-relation-view", "overview");
  }

  function renderEdit(controller, mount, config) {
    clear(mount);
    var doc = mount.ownerDocument;
    var state = controller.getState();
    var question = controller.getQuestion();
    var questionIndex = controller.getQuestionIndex();
    var selectedIds = controller.getSelectedGroupIds(question);
    var reverse = config.direction === "target_to_source";
    var itemLabel = reverse ? "Target" : "Source";
    var groupLabel = reverse ? "Source" : "Target";

    var header = makeElement(doc, "header", "atg-v4-relation__header");
    header.appendChild(makeElement(
      doc, "div", "atg-v4-relation__eyebrow",
      itemLabel + " \u2192 " + groupLabel
    ));
    if (state.items.length > 1) {
      header.appendChild(makeButton(
        doc, "Overview", "atg-v4-relation__overview-button", false,
        function () { controller.toggleOverview(); }
      ));
    }
    mount.appendChild(header);

    var prompt = makeElement(doc, "section", "atg-v4-relation__question");
    if (state.items.length > 1) {
      var nav = makeElement(doc, "nav", "atg-v4-relation__question-navigation");
      nav.setAttribute("aria-label", "Question navigation");
      var previous = makeButton(
        doc, "\u2039", "atg-v4-relation__question-nav-button",
        questionIndex === 0,
        function () { controller.moveQuestion(-1); }
      );
      previous.setAttribute("aria-label", "Previous question");
      nav.appendChild(previous);
      var position = makeElement(
        doc, "span", "atg-v4-relation__question-position",
        (questionIndex + 1) + " / " + state.items.length
      );
      position.setAttribute(
        "aria-label",
        "Question " + (questionIndex + 1) + " of " + state.items.length
      );
      nav.appendChild(position);
      var next = makeButton(
        doc, "\u203a", "atg-v4-relation__question-nav-button",
        questionIndex >= state.items.length - 1,
        function () { controller.moveQuestion(1); }
      );
      next.setAttribute("aria-label", "Next question");
      nav.appendChild(next);
      prompt.appendChild(nav);
    }
    var questionText = makeElement(doc, "h2", "atg-v4-relation__question-text");
    appendPresentation(questionText, question);
    prompt.appendChild(questionText);
    mount.appendChild(prompt);

    var pool = makeElement(doc, "section", "atg-v4-relation__pool");
    pool.appendChild(makeElement(
      doc, "h3", "atg-v4-relation__pool-title",
      "Choose related " + groupLabel.toLowerCase() + "s"
    ));
    var options = makeElement(doc, "div", "atg-v4-relation__options");
    var focusedOption = null;
    var groupIndex = controller.getGroupIndex();
    state.groups.forEach(function (group, index) {
      var selected = selectedIds.indexOf(group.id) !== -1;
      var focused = index === groupIndex;
      var classes = "atg-v4-relation__option";
      if (selected) classes += " is-selected";
      if (focused) classes += " is-focused";
      var button = makeButton(
        doc, "", classes, false,
        function () { controller.toggleGroup(group.id); }
      );
      button.setAttribute("aria-current", focused ? "true" : "false");
      if (focused) focusedOption = button;
      button.appendChild(makeElement(
        doc, "span", "atg-v4-relation__option-marker", selected ? "\u2713" : ""
      ));
      appendPresentation(button, group);
      button.setAttribute("aria-pressed", selected ? "true" : "false");
      button.setAttribute(
        "aria-label",
        group.display + (selected ? ", selected" : ", not selected")
      );
      options.appendChild(button);
    });
    if (focusedOption && typeof focusedOption.scrollIntoView === "function") {
      focusedOption.scrollIntoView({ block: "nearest", behavior: "auto" });
    }
    if (!state.groups.length) {
      options.appendChild(makeElement(
        doc, "p", "atg-v4-relation__empty", "No options available."
      ));
    }
    pool.appendChild(options);
    mount.appendChild(pool);
    mount.setAttribute("data-atg-v4-relation-view", "edit");
  }

  function renderFront(controller, mount, config) {
    if (controller.getView() === "overview") {
      renderOverview(controller, mount, config);
    } else {
      renderEdit(controller, mount, config);
    }
  }

  function createResultController(panels) {
    var focusIndex = -1;

    function focus(index) {
      if (!Number.isInteger(index) || index < 0 || index >= panels.length) return false;
      if (focusIndex >= 0) {
        panels[focusIndex].className = panels[focusIndex].className
          .replace(/\bis-focused\b/g, "").replace(/\s+/g, " ").trim();
        panels[focusIndex].setAttribute("aria-current", "false");
      }
      focusIndex = index;
      if (panels[focusIndex].className.indexOf("is-focused") === -1) {
        panels[focusIndex].className += " is-focused";
      }
      panels[focusIndex].setAttribute("aria-current", "true");
      if (typeof panels[focusIndex].scrollIntoView === "function") {
        panels[focusIndex].scrollIntoView({ block: "nearest", behavior: "auto" });
      }
      return true;
    }

    focus(0);
    return {
      moveResult: function (delta) {
        if (delta !== -1 && delta !== 1) return false;
        return focus(focusIndex + delta);
      },
      getFocusIndex: function () { return focusIndex; }
    };
  }

  function renderResult(model, state, evaluation, mount) {
    clear(mount);
    var doc = mount.ownerDocument;
    var summary = evaluation.summary;
    var summaryPanel = makeElement(doc, "section", "atg-v4-relation__summary");
    var summaryText = summary.matchedCorrectLinks + " / " +
      summary.totalCorrectLinks + " correct links";
    if (summary.incorrectLinks) {
      summaryText += " \u00b7 " + summary.incorrectLinks + " extra";
    }
    summaryPanel.appendChild(makeElement(
      doc, "h2", "atg-v4-relation__summary-title",
      evaluation.allCorrect ? "All relations correct" : "Relation results"
    ));
    summaryPanel.appendChild(makeElement(
      doc, "p", "atg-v4-relation__summary-text", summaryText
    ));
    mount.appendChild(summaryPanel);

    var itemLookup = Object.create(null);
    var groupLookup = Object.create(null);
    model.items.forEach(function (item) { itemLookup["$" + item.id] = item; });
    model.groups.forEach(function (group) { groupLookup["$" + group.id] = group; });

    var results = makeElement(doc, "div", "atg-v4-relation__results");
    var resultPanels = [];
    evaluation.items.forEach(function (result) {
      var panel = makeElement(
        doc, "section", "atg-v4-relation__result atg-v4-relation__result--" + result.status
      );
      var item = itemLookup["$" + result.itemId] || { display: result.itemId };
      var title = makeElement(doc, "h3", "atg-v4-relation__result-question");
      appendPresentation(title, item);
      panel.appendChild(title);

      var list = makeElement(doc, "ul", "atg-v4-relation__result-links");
      result.matchedGroupIds.forEach(function (id) {
        appendResultLink(list, groupLookup["$" + id], "correct", "Correct");
      });
      result.missingGroupIds.forEach(function (id) {
        appendResultLink(list, groupLookup["$" + id], "missing", "Missing");
      });
      result.incorrectGroupIds.forEach(function (id) {
        appendResultLink(list, groupLookup["$" + id], "incorrect", "Extra");
      });
      if (!list.children.length) {
        list.appendChild(makeElement(
          doc, "li", "atg-v4-relation__result-empty", "No relations selected."
        ));
      }
      panel.appendChild(list);
      panel.appendChild(makeElement(
        doc, "p", "atg-v4-relation__result-status", result.status
      ));
      results.appendChild(panel);
      resultPanels.push(panel);
    });
    mount.appendChild(results);
    mount.setAttribute("data-atg-v4-relation-result-state", "restored");
    return createResultController(resultPanels);
  }

  function appendResultLink(list, entry, status, label) {
    var doc = list.ownerDocument;
    var item = makeElement(doc, "li", "atg-v4-relation__result-link is-" + status);
    item.appendChild(makeElement(
      doc, "span", "atg-v4-relation__result-marker",
      status === "correct" ? "\u2713" : status === "missing" ? "\u2212" : "\u00d7"
    ));
    if (label) {
      item.appendChild(makeElement(doc, "span", "atg-v4-relation__result-kind", label));
    }
    appendPresentation(item, entry || { display: "" });
    list.appendChild(item);
  }


  function registerGlobalAction(name, handler) {
    var templateApi = root.AnkiTemplate;
    if (!templateApi || typeof templateApi.registerGlobalAction !== "function") {
      return false;
    }
    return templateApi.registerGlobalAction(name, handler);
  }

  function currentFrontController() {
    if (!root.document) return null;
    var cardRoot = root.document.querySelector(".anki-component-card--front");
    if (!cardRoot || typeof cardRoot.querySelector !== "function") return null;
    var host = cardRoot.querySelector("[data-atg-v4-relation]");
    return host && host._atgV4RelationController || null;
  }

  function currentBackResultsController() {
    if (!root.document) return null;
    var cardRoot = root.document.querySelector(".anki-component-card--back");
    if (!cardRoot || typeof cardRoot.querySelectorAll !== "function") return null;
    var hosts = cardRoot.querySelectorAll("[data-atg-v4-relation-result]");
    for (var index = 0; index < hosts.length; index += 1) {
      if (hosts[index]._atgV4RelationResultsController) {
        return hosts[index]._atgV4RelationResultsController;
      }
    }
    return null;
  }

  function frontAction(method, argument) {
    var controller = currentFrontController();
    if (!controller || controller.getView() !== "edit") return false;
    return controller[method](argument);
  }

  function optionFocusAction(delta) {
    var results = currentBackResultsController();
    if (results) return results.moveResult(delta);
    return frontAction("moveGroup", delta);
  }

  function registerRelationActions() {
    registerGlobalAction("relation.option_previous", function () {
      return optionFocusAction(-1);
    });
    registerGlobalAction("relation.option_next", function () {
      return optionFocusAction(1);
    });
    registerGlobalAction("relation.question_previous", function () {
      return frontAction("moveQuestion", -1);
    });
    registerGlobalAction("relation.question_next", function () {
      return frontAction("moveQuestion", 1);
    });
    registerGlobalAction("relation.answer_toggle", function () {
      return frontAction("toggleFocusedGroup");
    });
    registerGlobalAction("relation.overview_toggle", function () {
      var controller = currentFrontController();
      return controller ? controller.toggleOverview() : false;
    });
  }

  function readConfig(host) {
    try {
      return JSON.parse(host.getAttribute("data-atg-v4-relation-config") || "{}");
    } catch (error) {
      return null;
    }
  }

  function readEnvironment(host, config) {
    var nodes = host.querySelectorAll("[data-atg-v4-relation-field]");
    var fields = Object.create(null);
    for (var index = 0; index < nodes.length; index += 1) {
      var name = nodes[index].getAttribute("data-atg-v4-relation-field");
      if (name && !hasOwn(fields, name)) fields[name] = nodes[index].innerHTML || "";
    }
    var required = ["source_pool", "target_pool", "expected_relations"];
    for (var requiredIndex = 0; requiredIndex < required.length; requiredIndex += 1) {
      if (!hasOwn(fields, required[requiredIndex])) {
        throw new Error("Missing Relation field carrier " + required[requiredIndex] + ".");
      }
    }
    var context = { config: config, fields: fields };
    var scope = "";
    var cardRoot = typeof host.closest === "function"
      ? host.closest(".anki-component-card") : null;
    if (cardRoot && cardRoot.className) {
      scope = String(cardRoot.className).split(/\s+/).filter(function (name) {
        return name.indexOf("atg-scope-") === 0;
      })[0] || "";
    }
    return {
      fields: fields,
      context: context,
      identity: { taskId: config.id, scope: scope }
    };
  }

  function getNodes(scope, selector) {
    var nodes = [];
    if (!scope) return nodes;
    if (typeof scope.matches === "function" && scope.matches(selector)) {
      nodes.push(scope);
    }
    if (typeof scope.querySelectorAll === "function") {
      var found = scope.querySelectorAll(selector);
      for (var index = 0; index < found.length; index += 1) nodes.push(found[index]);
    }
    return nodes;
  }

  function initializeFront(scope, storage, idOptions) {
    var hosts = getNodes(scope || root.document, "[data-atg-v4-relation]");
    hosts.forEach(function (host) {
      if (host._atgV4RelationInitialized) return;
      host._atgV4RelationInitialized = true;
      var mount = host.querySelector("[data-atg-v4-relation-mount]");
      var config = readConfig(host);
      if (!mount || !config) {
        if (mount) showMessage(mount, "Relation could not start", "The task configuration is invalid.");
        warn("RELATION_CONFIG_INVALID", "Relation host has no valid mount point or configuration.");
        return;
      }
      try {
        var environment = readEnvironment(host, config);
        var parsed = parseData(config, environment.fields);
        if (!parsed.valid) throw new Error(parsed.errors[0].message);
        var model = buildModel(parsed, config.direction);
        if (!model.valid) throw new Error(model.errors[0].message);
        if (!model.items.length || !model.groups.length) {
          throw new Error("Relation requires at least one prompt and one option.");
        }

        var started = begin(model, environment.identity, environment.context, storage, idOptions);
        if (!started.state) throw new Error("Relation attempt could not be created.");
        var controller = createController(
          started.state,
          started.key,
          storage,
          function (state, itemIndex, view) {
            renderFront(controller, mount, config);
          }
        );
        host._atgV4RelationController = controller;
        registerRelationActions();
        renderFront(controller, mount, config);
        if (!started.persisted) {
          warn("RELATION_ATTEMPT_NOT_PERSISTED",
            "The exercise is usable, but its selections may not be available on Back.",
            { reason: started.reason });
        }
      } catch (error) {
        showMessage(mount, "Relation could not start", error.message);
        warn("RELATION_INITIALIZATION_FAILED", error.message, { taskId: config.id });
      }
    });
  }

  function initializeBack(scope, storage) {
    var hosts = getNodes(scope || root.document, "[data-atg-v4-relation-result]");
    hosts.forEach(function (host) {
      if (host._atgV4RelationInitialized) return;
      host._atgV4RelationInitialized = true;
      var mount = host.querySelector("[data-atg-v4-relation-result-mount]");
      var config = readConfig(host);
      if (!mount || !config) {
        if (mount) showMessage(mount, "Relation result unavailable", "The task configuration is invalid.");
        warn("RELATION_RESULT_CONFIG_INVALID", "Relation result host has no valid mount point or configuration.");
        return;
      }
      try {
        var environment = readEnvironment(host, config);
        var parsed = parseData(config, environment.fields);
        if (!parsed.valid) throw new Error(parsed.errors[0].message);
        var model = buildModel(parsed, config.direction);
        if (!model.valid) throw new Error(model.errors[0].message);
        var restored = restore(environment.identity, environment.context, storage);
        if (!restored.ok) {
          var detail = restored.reason === "missing"
            ? "No saved attempt was found for this card."
            : "The saved attempt could not be restored (" + restored.reason + ").";
          showMessage(mount, "Relation result unavailable", detail);
          warn("RELATION_ATTEMPT_RESTORE_FAILED", detail, { taskId: config.id });
          return;
        }
        var evaluation = evaluateAttempt(restored.state, model.expectedPairs);
        if (!evaluation.valid) throw new Error(evaluation.errors[0].message);
        host._atgV4RelationResultsController =
          renderResult(model, restored.state, evaluation, mount);
        registerRelationActions();
      } catch (error) {
        showMessage(mount, "Relation result unavailable", error.message);
        warn("RELATION_RESULT_INITIALIZATION_FAILED", error.message, { taskId: config.id });
      }
    });
  }

  api.parseData = parseData;
  api.buildModel = buildModel;
  api.signature = persistence.signature;
  api.storageKey = storageKey;
  api.validate = validateAttempt;
  api.create = createAttempt;
  api.togglePair = togglePair;
  api.selectedGroupIds = selectedGroupIds;
  api.evaluate = evaluateAttempt;
  api.save = save;
  api.load = load;
  api.begin = begin;
  api.restore = restore;
  api.createController = createController;
  api.createResultController = createResultController;
  api.registerActions = registerRelationActions;
  api.initializeFront = initializeFront;
  api.initializeBack = initializeBack;
  registerRelationActions();
})(typeof window !== "undefined" ? window : globalThis);
