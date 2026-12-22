/* Component Mode v4 Reorder task runtime. */
(function (root) {
  "use strict";
  var api = root.AnkiTemplateV4Reorder = root.AnkiTemplateV4Reorder || {};
  var persistence = root.AnkiTemplateAttemptPersistence;
  if (!persistence) throw new Error("Shared attempt persistence runtime is required.");

  function hasOwn(value, key) { return Object.prototype.hasOwnProperty.call(value, key); }
  function isObject(value) { return Boolean(value) && typeof value === "object" && !Array.isArray(value); }
  function clone(value) { return JSON.parse(JSON.stringify(value)); }
  function fail(code, message) { return { valid: false, errors: [{ code: code, message: message }] }; }
  function warn(code, message, context) {
    var templateApi = root.AnkiTemplate;
    if (templateApi && typeof templateApi.reportDiagnostic === "function") {
      templateApi.reportDiagnostic("WARNING", code, message, context || {});
    } else if (root.console && typeof root.console.warn === "function") {
      root.console.warn("Anki Template Generator v4 [" + code + "]: " + message);
    }
  }

  function numberParts(value) {
    var text = String(value).trim();
    if (!/^[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?$/.test(text)) {
      throw new Error("expected a finite number, found " + JSON.stringify(text));
    }
    var negative = text.charAt(0) === "-";
    if (text.charAt(0) === "-" || text.charAt(0) === "+") text = text.slice(1);
    var exponentParts = text.split(/[eE]/);
    var exponent = exponentParts.length > 1 ? Number(exponentParts[1]) : 0;
    if (!isFinite(exponent) || Math.floor(exponent) !== exponent ||
        Math.abs(exponent) > 9007199254740991) {
      throw new Error("numeric exponent is outside the supported range.");
    }
    var mantissa = exponentParts[0].split(".");
    var fractionLength = mantissa.length > 1 ? mantissa[1].length : 0;
    var digits = (mantissa[0] + (mantissa[1] || "")).replace(/^0+/, "");
    if (digits === "") return { sign: 0, digits: "0", order: 0 };
    return {
      sign: negative ? -1 : 1,
      digits: digits,
      order: digits.length + exponent - fractionLength
    };
  }

  function compareNumbers(left, right) {
    var a = numberParts(left);
    var b = numberParts(right);
    if (a.sign !== b.sign) return a.sign < b.sign ? -1 : 1;
    if (a.sign === 0) return 0;
    if (a.order !== b.order) {
      var magnitude = a.order < b.order ? -1 : 1;
      return a.sign < 0 ? -magnitude : magnitude;
    }
    var length = Math.max(a.digits.length, b.digits.length);
    for (var index = 0; index < length; index += 1) {
      var leftDigit = index < a.digits.length ? a.digits.charAt(index) : "0";
      var rightDigit = index < b.digits.length ? b.digits.charAt(index) : "0";
      if (leftDigit !== rightDigit) {
        var result = leftDigit < rightDigit ? -1 : 1;
        return a.sign < 0 ? -result : result;
      }
    }
    return 0;
  }

  function parseData(config, rawValue) {
    if (!isObject(config) || !isObject(config.items) ||
        typeof config.id !== "string" || !config.id) {
      return fail("REORDER_CONFIG_INVALID", "Reorder configuration is incomplete.");
    }
    var contentApi = root.AnkiTemplateV4Content;
    if (!contentApi || typeof contentApi.parseTable !== "function") {
      return fail("REORDER_PARSER_MISSING", "The v4 Content/Table parser must load before Reorder.");
    }
    try {
      var rows = contentApi.parseTable(
        typeof rawValue === "string" ? rawValue : "",
        config.items.columns,
        config.items.row_separator || "\n|",
        config.items.column_separator || "~"
      );
      if (!rows.length) throw new Error("Reorder Table must contain at least one row.");
      var items = rows.map(function (row, index) {
        if (!isObject(row) || typeof row.position !== "string" ||
            typeof row.value !== "string") {
          throw new Error("Reorder row " + (index + 1) +
            " requires position:number and value:text cells.");
        }
        numberParts(row.position);
        return { id: "row-" + (index + 1), position: row.position, display: row.value };
      });
      var canonical = items.slice().sort(function (left, right) {
        return compareNumbers(left.position, right.position);
      });
      for (var index = 1; index < canonical.length; index += 1) {
        if (compareNumbers(canonical[index - 1].position, canonical[index].position) === 0) {
          throw new Error("Reorder position values must be unique.");
        }
      }
      return {
        valid: true,
        errors: [],
        items: items,
        canonicalIds: canonical.map(function (item) { return item.id; })
      };
    } catch (error) {
      return fail("REORDER_DATA_INVALID", error && error.message
        ? error.message : "Reorder data could not be parsed.");
    }
  }

  function shuffleIds(ids, random) {
    var result = ids.slice();
    var randomValue = typeof random === "function" ? random : Math.random;
    for (var index = result.length - 1; index > 0; index -= 1) {
      var target = Math.floor(randomValue() * (index + 1));
      var current = result[index];
      result[index] = result[target];
      result[target] = current;
    }
    return result;
  }

  function validateAttempt(state, expected) {
    expected = expected || {};
    if (!isObject(state) || state.schemaVersion !== 1) {
      return fail("REORDER_ATTEMPT_SCHEMA_INVALID", "Attempt state must use schemaVersion 1.");
    }
    if (typeof state.taskId !== "string" || !state.taskId ||
        typeof state.attemptId !== "string" || !state.attemptId ||
        typeof state.contextSignature !== "string" || !state.contextSignature) {
      return fail("REORDER_ATTEMPT_IDENTITY_INVALID", "Task, attempt, and context identity are required.");
    }
    if (hasOwn(expected, "taskId") && state.taskId !== expected.taskId) {
      return fail("REORDER_ATTEMPT_TASK_MISMATCH", "Saved attempt belongs to a different Reorder task.");
    }
    if (hasOwn(expected, "contextSignature") &&
        state.contextSignature !== expected.contextSignature) {
      return fail("REORDER_ATTEMPT_CONTEXT_MISMATCH", "Saved attempt belongs to different Reorder data.");
    }
    if (!Array.isArray(state.items) || !state.items.length ||
        !Array.isArray(state.canonicalIds) || !Array.isArray(state.orderIds) ||
        state.items.length !== state.canonicalIds.length ||
        state.items.length !== state.orderIds.length ||
        !(state.selectedId === null || typeof state.selectedId === "string")) {
      return fail("REORDER_ATTEMPT_SHAPE_INVALID", "Attempt must contain items, canonical order, submitted order, and a focused item.");
    }
    var itemMap = Object.create(null);
    var positions = [];
    for (var index = 0; index < state.items.length; index += 1) {
      var item = state.items[index];
      if (!isObject(item) || typeof item.id !== "string" || !item.id ||
          typeof item.position !== "string" || typeof item.display !== "string" ||
          hasOwn(itemMap, "$" + item.id)) {
        return fail("REORDER_ATTEMPT_ITEM_INVALID", "Attempt contains an invalid item or duplicate row ID.");
      }
      try { numberParts(item.position); } catch (error) {
        return fail("REORDER_ATTEMPT_POSITION_INVALID", "Attempt contains an invalid numeric position.");
      }
      itemMap["$" + item.id] = item;
      positions.push(item.position);
    }
    var sortedPositions = positions.slice().sort(compareNumbers);
    for (var p = 1; p < sortedPositions.length; p += 1) {
      if (compareNumbers(sortedPositions[p - 1], sortedPositions[p]) === 0) {
        return fail("REORDER_ATTEMPT_POSITION_DUPLICATE", "Attempt contains duplicate numeric positions.");
      }
    }
    var canonicalItems = state.items.slice().sort(function (left, right) {
      return compareNumbers(left.position, right.position);
    });
    var canonicalSeen = Object.create(null);
    for (var c = 0; c < state.canonicalIds.length; c += 1) {
      var canonicalId = state.canonicalIds[c];
      if (typeof canonicalId !== "string" ||
          !hasOwn(itemMap, "$" + canonicalId) ||
          hasOwn(canonicalSeen, "$" + canonicalId) ||
          canonicalId !== canonicalItems[c].id) {
        return fail("REORDER_ATTEMPT_CANONICAL_INVALID", "Canonical order must contain every row once in numeric position order.");
      }
      canonicalSeen["$" + canonicalId] = true;
    }
    var orderSeen = Object.create(null);
    for (var o = 0; o < state.orderIds.length; o += 1) {
      var orderId = state.orderIds[o];
      if (typeof orderId !== "string" ||
          !hasOwn(itemMap, "$" + orderId) ||
          hasOwn(orderSeen, "$" + orderId)) {
        return fail("REORDER_ATTEMPT_ORDER_INVALID", "Submitted order must contain every row exactly once.");
      }
      orderSeen["$" + orderId] = true;
    }
    if (state.selectedId !== null && !hasOwn(itemMap, "$" + state.selectedId)) {
      return fail("REORDER_ATTEMPT_FOCUS_INVALID", "Focused row must belong to this attempt.");
    }
    return { valid: true, errors: [] };
  }

  function createAttempt(parsed, metadata, random) {
    metadata = metadata || {};
    if (!parsed || parsed.valid !== true ||
        !Array.isArray(parsed.items) || !Array.isArray(parsed.canonicalIds)) {
      return fail("REORDER_ATTEMPT_SOURCE_INVALID", "A valid parsed Reorder Table is required.");
    }
    if (typeof metadata.taskId !== "string" || !metadata.taskId ||
        typeof metadata.attemptId !== "string" || !metadata.attemptId ||
        typeof metadata.contextSignature !== "string" || !metadata.contextSignature) {
      return fail("REORDER_ATTEMPT_METADATA_INVALID", "taskId, attemptId, and contextSignature are required.");
    }
    var orderIds = shuffleIds(parsed.items.map(function (item) { return item.id; }), random);
    var state = {
      schemaVersion: 1,
      taskId: metadata.taskId,
      attemptId: metadata.attemptId,
      contextSignature: metadata.contextSignature,
      items: parsed.items.map(function (item) {
        return { id: item.id, position: item.position, display: item.display };
      }),
      canonicalIds: parsed.canonicalIds.slice(),
      orderIds: orderIds,
      selectedId: orderIds.length ? orderIds[0] : null
    };
    var checked = validateAttempt(state);
    return checked.valid ? { valid: true, errors: [], state: state } : checked;
  }

  function select(state, itemId) {
    var checked = validateAttempt(state);
    if (!checked.valid) return checked;
    if (typeof itemId !== "string" || state.orderIds.indexOf(itemId) === -1) {
      return fail("REORDER_FOCUS_INVALID", "Focused row is not part of this Reorder attempt.");
    }
    var next = clone(state);
    next.selectedId = itemId;
    return { valid: true, errors: [], state: next };
  }

  function moveTo(state, itemId, targetIndex) {
    var checked = validateAttempt(state);
    if (!checked.valid) return checked;
    if (typeof itemId !== "string" || Math.floor(targetIndex) !== targetIndex ||
        targetIndex < 0 || targetIndex >= state.orderIds.length) {
      return fail("REORDER_MOVE_INVALID", "Move must target a known row and a valid list position.");
    }
    var currentIndex = state.orderIds.indexOf(itemId);
    if (currentIndex < 0) {
      return fail("REORDER_MOVE_INVALID", "Moved row is not part of this Reorder attempt.");
    }
    var next = clone(state);
    next.orderIds.splice(currentIndex, 1);
    next.orderIds.splice(targetIndex, 0, itemId);
    next.selectedId = itemId;
    return { valid: true, errors: [], state: next };
  }

  function evaluateAttempt(state) {
    var checked = validateAttempt(state);
    if (!checked.valid) return checked;
    var itemMap = Object.create(null);
    state.items.forEach(function (item) { itemMap["$" + item.id] = item; });
    var positions = state.orderIds.map(function (submittedId, index) {
      var expectedId = state.canonicalIds[index];
      var submitted = itemMap["$" + submittedId];
      var expected = itemMap["$" + expectedId];
      return {
        position: index + 1,
        submittedId: submittedId,
        expectedId: expectedId,
        submittedDisplay: submitted.display,
        expectedDisplay: expected.display,
        status: submittedId === expectedId ? "correct" : "incorrect"
      };
    });
    var correctPositions = positions.filter(function (item) {
      return item.status === "correct";
    }).length;
    return {
      valid: true,
      errors: [],
      allCorrect: positions.length > 0 && correctPositions === positions.length,
      summary: {
        totalPositions: positions.length,
        correctPositions: correctPositions,
        incorrectPositions: positions.length - correctPositions
      },
      positions: positions
    };
  }

  function storageKey(identity, contextSignature) {
    if (!isObject(identity) || typeof identity.taskId !== "string" ||
        !identity.taskId || typeof contextSignature !== "string" || !contextSignature) return null;
    var scope = typeof identity.scope === "string" && identity.scope
      ? identity.scope : "default";
    return persistence.storageKey("atg:reorder:v4:", {
      cardId: scope + ":" + contextSignature,
      activityId: identity.taskId
    });
  }

  function save(key, state, storage) {
    return persistence.save(key, state, validateAttempt, storage);
  }
  function load(key, expected, storage) {
    return persistence.load(key, expected, validateAttempt, [
      "REORDER_ATTEMPT_CONTEXT_MISMATCH",
      "REORDER_ATTEMPT_TASK_MISMATCH"
    ], storage);
  }
  function remove(key, storage) { return persistence.remove(key, storage); }

  function begin(parsed, identity, context, storage, options) {
    var contextHash = persistence.contextSignature(context);
    var key = storageKey(identity, contextHash);
    if (!key) return { ok: false, reason: "invalid_identity_or_context" };
    var attemptId = persistence.createAttemptId(options);
    if (!attemptId) return { ok: false, reason: "attempt_id_failed" };
    var created = createAttempt(parsed, {
      taskId: identity.taskId,
      attemptId: attemptId,
      contextSignature: contextHash
    }, options && options.shuffle);
    if (!created.valid) return {
      ok: false, reason: "invalid_source", errors: created.errors
    };
    var cleared = remove(key, storage);
    if (!cleared.ok) return {
      ok: false, reason: cleared.reason, key: key, persisted: false
    };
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
    var contextHash = persistence.contextSignature(context);
    var key = storageKey(identity, contextHash);
    if (!key) return { ok: false, reason: "invalid_identity_or_context" };
    var restored = load(key, {
      taskId: identity.taskId,
      contextSignature: contextHash
    }, storage);
    if (!restored.ok) {
      return { ok: false, reason: restored.reason, key: key, errors: restored.errors || [] };
    }
    return { ok: true, key: key, state: restored.state };
  }

  function createController(initialState, key, storage, onChange) {
    var checked = validateAttempt(initialState);
    if (!checked.valid) return { valid: false, error: checked.errors[0].message };
    var state = clone(initialState);
    function persist(next, silent) {
      var saved = key ? save(key, next, storage) : { ok: false };
      if (!saved.ok) return false;
      state = next;
      if (!silent && typeof onChange === "function") onChange(controller);
      return true;
    }
    var controller = {
      valid: true,
      getState: function () { return clone(state); },
      getIndex: function () { return state.orderIds.indexOf(state.selectedId); },
      select: function (itemId, silent) {
        var changed = select(state, itemId);
        if (!changed.valid) return false;
        if (changed.state.selectedId === state.selectedId) return true;
        return persist(changed.state, silent === true);
      },
      focus: function (delta) {
        if (delta !== -1 && delta !== 1) return false;
        var index = state.orderIds.indexOf(state.selectedId);
        var target = index + delta;
        if (target < 0 || target >= state.orderIds.length) return false;
        return controller.select(state.orderIds[target]);
      },
      move: function (delta) {
        if (delta !== -1 && delta !== 1) return false;
        var index = state.orderIds.indexOf(state.selectedId);
        var target = index + delta;
        if (index < 0 || target < 0 || target >= state.orderIds.length) return false;
        return controller.moveTo(state.selectedId, target);
      },
      moveTo: function (itemId, targetIndex) {
        var changed = moveTo(state, itemId, targetIndex);
        if (!changed.valid) return false;
        var sameOrder = changed.state.orderIds.every(function (id, index) {
          return id === state.orderIds[index];
        });
        if (sameOrder && changed.state.selectedId === state.selectedId) return false;
        return persist(changed.state, false);
      }
    };
    return controller;
  }

  function createResultController(nodes) {
    nodes = Array.isArray(nodes) ? nodes : [];
    var index = nodes.length ? 0 : -1;
    function apply() {
      nodes.forEach(function (node, nodeIndex) {
        if (!node) return;
        var focused = nodeIndex === index;
        if (node.classList && typeof node.classList.toggle === "function") {
          node.classList.toggle("is-focused", focused);
        }
        if (typeof node.setAttribute === "function") {
          node.setAttribute("aria-current", focused ? "true" : "false");
        }
      });
      var current = nodes[index];
      if (current && typeof current.scrollIntoView === "function") {
        try { current.scrollIntoView({ block: "nearest" }); }
        catch (error) { current.scrollIntoView(); }
      }
    }
    var controller = {
      getFocusIndex: function () { return index; },
      moveResult: function (delta) {
        if ((delta !== -1 && delta !== 1) || index < 0) return false;
        var next = index + delta;
        if (next < 0 || next >= nodes.length) return false;
        index = next;
        apply();
        return true;
      }
    };
    apply();
    return controller;
  }

  function makeElement(doc, tag, className, value) {
    var node = doc.createElement(tag);
    if (className) node.className = className;
    if (value !== undefined && value !== null) node.textContent = String(value);
    return node;
  }
  function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); }
  function showMessage(mount, title, detail) {
    clear(mount);
    var panel = makeElement(mount.ownerDocument, "section", "atg-v4-reorder__message");
    panel.appendChild(makeElement(mount.ownerDocument, "h3", "", title));
    if (detail) panel.appendChild(makeElement(mount.ownerDocument, "p", "", detail));
    mount.appendChild(panel);
  }
  function itemMap(state) {
    var result = Object.create(null);
    state.items.forEach(function (item) { result["$" + item.id] = item; });
    return result;
  }
  function updateFocusRows(list, selectedId) {
    var rows = list.querySelectorAll("[data-atg-v4-reorder-item]");
    for (var index = 0; index < rows.length; index += 1) {
      var selected = rows[index].getAttribute("data-atg-v4-reorder-item") === selectedId;
      rows[index].classList.toggle("is-focused", selected);
      rows[index].setAttribute("aria-current", selected ? "true" : "false");
      var button = rows[index].querySelector(".atg-v4-reorder__value");
      if (button) button.setAttribute("aria-pressed", selected ? "true" : "false");
    }
  }
  function clearDragIndicators(list) {
    var rows = list.querySelectorAll("[data-atg-v4-reorder-item]");
    for (var index = 0; index < rows.length; index += 1) {
      rows[index].classList.remove("is-dragging", "is-drop-target");
    }
  }
  function updateDropTarget(list, drag, itemId) {
    var rows = Array.prototype.slice.call(list.querySelectorAll("[data-atg-v4-reorder-item]"));
    var remaining = rows.filter(function (row) {
      return row.getAttribute("data-atg-v4-reorder-item") !== itemId;
    });
    var targetIndex = 0;
    remaining.forEach(function (row) {
      var rect = row.getBoundingClientRect();
      if (drag.clientY > rect.top + rect.height / 2) targetIndex += 1;
      row.classList.remove("is-drop-target");
    });
    drag.targetIndex = Math.max(0, Math.min(targetIndex, remaining.length));
    if (remaining[drag.targetIndex]) remaining[drag.targetIndex].classList.add("is-drop-target");
  }
  function findScrollableAncestor(list) {
    var doc = list.ownerDocument || root.document;
    var node = list;
    while (node) {
      var documentRoot = doc && (node === doc.body || node === doc.documentElement);
      if (!documentRoot && typeof root.getComputedStyle === "function") {
        try {
          var style = root.getComputedStyle(node);
          var overflowY = style && style.overflowY || "";
          if ((overflowY === "auto" || overflowY === "scroll" || overflowY === "overlay") &&
              node.scrollHeight > node.clientHeight + 1) return node;
        } catch (error) {}
      }
      if (doc && node === doc.documentElement) break;
      node = node.parentNode;
    }
    return null;
  }
  function pageScrollTop(doc) {
    if (typeof root.pageYOffset === "number") return root.pageYOffset;
    if (typeof root.scrollY === "number") return root.scrollY;
    var element = doc && (doc.scrollingElement || doc.documentElement || doc.body);
    return element ? Number(element.scrollTop) || 0 : 0;
  }
  function scrollBounds(target, doc) {
    if (target && typeof target.getBoundingClientRect === "function") {
      var rect = target.getBoundingClientRect();
      return {
        top: rect.top,
        bottom: typeof rect.bottom === "number"
          ? rect.bottom : rect.top + (target.clientHeight || 0)
      };
    }
    var height = Number(root.innerHeight) ||
      (doc && doc.documentElement && doc.documentElement.clientHeight) || 0;
    return { top: 0, bottom: height };
  }
  function edgeScrollDelta(target, clientY, doc) {
    var bounds = scrollBounds(target, doc);
    if (bounds.bottom <= bounds.top) return 0;
    var fromTop = clientY - bounds.top;
    if (fromTop < 56) return -Math.max(1, Math.ceil(10 * (56 - fromTop) / 56));
    var fromBottom = bounds.bottom - clientY;
    if (fromBottom < 56) return Math.max(1, Math.ceil(10 * (56 - fromBottom) / 56));
    return 0;
  }
  function scrollBy(target, delta, doc) {
    if (target) {
      target.scrollTop = (Number(target.scrollTop) || 0) + delta;
      return;
    }
    var before = pageScrollTop(doc);
    if (typeof root.scrollBy === "function") root.scrollBy(0, delta);
    if (Math.abs(pageScrollTop(doc) - before) < 0.5) {
      var element = doc && (doc.scrollingElement || doc.documentElement || doc.body);
      if (element) element.scrollTop = (Number(element.scrollTop) || 0) + delta;
    }
  }
  function stopEdgeScroll(drag) {
    if (drag.frame !== null && typeof root.cancelAnimationFrame === "function") {
      root.cancelAnimationFrame(drag.frame);
    }
    drag.frame = null;
  }
  function edgeScroll(drag, list, itemId) {
    if (!drag.active || !drag.moved || typeof root.requestAnimationFrame !== "function" ||
        drag.frame !== null) return;
    var doc = list.ownerDocument || root.document;
    function tick() {
      drag.frame = null;
      if (!drag.active || !drag.moved) return;
      var delta = edgeScrollDelta(drag.scrollTarget, drag.clientY, doc);
      if (!delta) return;
      var before = drag.scrollTarget
        ? Number(drag.scrollTarget.scrollTop) || 0 : pageScrollTop(doc);
      scrollBy(drag.scrollTarget, delta, doc);
      var after = drag.scrollTarget
        ? Number(drag.scrollTarget.scrollTop) || 0 : pageScrollTop(doc);
      if (Math.abs(after - before) < 0.5) return;
      updateDropTarget(list, drag, itemId);
      drag.frame = root.requestAnimationFrame(tick);
    }
    drag.frame = root.requestAnimationFrame(tick);
  }
  function bindDrag(handle, list, controller, itemId) {
    var drag = null;
    handle.addEventListener("pointerdown", function (event) {
      if (event.isPrimary === false || (event.button !== undefined && event.button !== 0)) return;
      if (event.cancelable) event.preventDefault();
      controller.select(itemId, true);
      updateFocusRows(list, itemId);
      drag = {
        pointerId: event.pointerId,
        startY: event.clientY,
        clientY: event.clientY,
        targetIndex: controller.getIndex(),
        scrollTarget: findScrollableAncestor(list),
        row: handle.parentNode,
        frame: null,
        active: true,
        moved: false
      };
      if (typeof handle.setPointerCapture === "function" && event.pointerId !== undefined) {
        try { handle.setPointerCapture(event.pointerId); } catch (error) {}
      }
    });
    handle.addEventListener("pointermove", function (event) {
      if (!drag || (drag.pointerId !== undefined && event.pointerId !== undefined &&
          drag.pointerId !== event.pointerId)) return;
      if (!drag.moved && Math.abs(event.clientY - drag.startY) < 5) return;
      drag.moved = true;
      drag.clientY = event.clientY;
      if (drag.row) drag.row.classList.add("is-dragging");
      updateDropTarget(list, drag, itemId);
      edgeScroll(drag, list, itemId);
    });
    function finish(cancelled) {
      if (!drag) return;
      var completed = drag;
      drag = null;
      completed.active = false;
      stopEdgeScroll(completed);
      clearDragIndicators(list);
      if (!cancelled && completed.moved) controller.moveTo(itemId, completed.targetIndex);
      else updateFocusRows(list, controller.getState().selectedId);
    }
    handle.addEventListener("pointerup", function () { finish(false); });
    handle.addEventListener("pointercancel", function () { finish(true); });
    handle.addEventListener("lostpointercapture", function () { finish(true); });
  }

  function renderFront(controller, mount) {
    clear(mount);
    var doc = mount.ownerDocument;
    var state = controller.getState();
    var items = itemMap(state);
    var header = makeElement(doc, "header", "atg-v4-reorder__header");
    header.appendChild(makeElement(doc, "h3", "atg-v4-reorder__title", "Arrange the items"));
    header.appendChild(makeElement(doc, "span", "atg-v4-reorder__counter", state.orderIds.length + " items"));
    mount.appendChild(header);
    mount.appendChild(makeElement(
      doc, "p", "atg-v4-reorder__instruction",
      "Select a row, then drag its handle or use the move actions to change the order."
    ));
    var list = makeElement(doc, "ol", "atg-v4-reorder__list");
    list.setAttribute("aria-label", "Items to arrange");
    state.orderIds.forEach(function (id, index) {
      var item = items["$" + id];
      var focused = id === state.selectedId;
      var row = makeElement(doc, "li", "atg-v4-reorder__row" + (focused ? " is-focused" : ""));
      row.setAttribute("data-atg-v4-reorder-item", id);
      row.setAttribute("aria-current", focused ? "true" : "false");
      row.appendChild(makeElement(doc, "span", "atg-v4-reorder__index", index + 1));
      var value = makeElement(doc, "button", "atg-v4-reorder__value", item.display);
      value.type = "button";
      value.setAttribute("aria-pressed", focused ? "true" : "false");
      value.addEventListener("click", function () { controller.select(id); });
      row.appendChild(value);
      var handle = makeElement(doc, "button", "atg-v4-reorder__handle", "↕");
      handle.type = "button";
      handle.setAttribute("aria-label", "Drag to reorder " + item.display);
      handle.addEventListener("keydown", function (event) {
        if (event.key === "ArrowUp" || event.key === "ArrowDown") {
          if (event.cancelable) event.preventDefault();
          controller.select(id);
          controller.move(event.key === "ArrowUp" ? -1 : 1);
        }
      });
      row.appendChild(handle);
      list.appendChild(row);
      bindDrag(handle, list, controller, id);
    });
    mount.appendChild(list);
    var focusedRow = list.querySelector(
      '[data-atg-v4-reorder-item="' + String(state.selectedId) + '"]'
    );
    var focusedValue = focusedRow && focusedRow.querySelector(".atg-v4-reorder__value");
    if (focusedValue && typeof focusedValue.focus === "function") focusedValue.focus();
  }

  function renderBack(mount, evaluation) {
    clear(mount);
    var doc = mount.ownerDocument;
    var header = makeElement(doc, "header", "atg-v4-reorder__result-header");
    header.appendChild(makeElement(doc, "h3", "atg-v4-reorder__result-title", "Your order"));
    header.appendChild(makeElement(
      doc, "p", "atg-v4-reorder__summary",
      evaluation.summary.correctPositions + " / " +
      evaluation.summary.totalPositions + " positions correct"
    ));
    mount.appendChild(header);
    var list = makeElement(doc, "ol", "atg-v4-reorder__results");
    list.setAttribute("aria-label", "Order evaluation");
    evaluation.positions.forEach(function (result) {
      var row = makeElement(doc, "li", "atg-v4-reorder__result-row is-" + result.status);
      row.setAttribute("data-atg-v4-reorder-result-item", result.submittedId);
      row.appendChild(makeElement(doc, "span", "atg-v4-reorder__result-position", result.position));
      row.appendChild(makeElement(doc, "span", "atg-v4-reorder__result-value", result.submittedDisplay));
      row.appendChild(makeElement(
        doc, "span", "atg-v4-reorder__result-status",
        result.status === "correct" ? "Correct" : "Incorrect"
      ));
      if (result.status !== "correct") {
        var expected = makeElement(doc, "div", "atg-v4-reorder__expected");
        expected.appendChild(makeElement(doc, "span", "atg-v4-reorder__expected-label", "Expected"));
        expected.appendChild(makeElement(doc, "span", "atg-v4-reorder__expected-value", result.expectedDisplay));
        row.appendChild(expected);
      }
      list.appendChild(row);
    });
    mount.appendChild(list);
    var nodes = Array.prototype.slice.call(list.querySelectorAll("[data-atg-v4-reorder-result-item]"));
    return createResultController(nodes);
  }

  function readConfig(host) {
    try { return JSON.parse(host.getAttribute("data-atg-v4-reorder-config") || "{}"); }
    catch (error) { return null; }
  }
  function readRaw(host) {
    var carrier = host.querySelector('[data-atg-v4-reorder-field="items"]');
    return carrier ? carrier.innerHTML || "" : "";
  }
  function makeEnvironment(host, config) {
    var raw = readRaw(host);
    var context = { version: 1, task: config, raw: raw };
    var cardRoot = host.closest ? host.closest(".anki-component-card") : null;
    var scope = "";
    if (cardRoot && cardRoot.className) {
      scope = String(cardRoot.className).split(/\s+/).filter(function (name) {
        return name.indexOf("atg-scope-") === 0;
      })[0] || "";
    }
    return {
      raw: raw,
      context: context,
      identity: { taskId: config.id, scope: scope || "atg-v4-reorder" }
    };
  }
  function currentFrontController() {
    if (!root.document) return null;
    var card = root.document.querySelector(".anki-component-card--front");
    if (!card) return null;
    var host = card.querySelector("[data-atg-v4-reorder]");
    return host && host._atgV4ReorderController || null;
  }
  function currentBackController() {
    if (!root.document) return null;
    var card = root.document.querySelector(".anki-component-card--back");
    if (!card) return null;
    var hosts = card.querySelectorAll("[data-atg-v4-reorder-result]");
    for (var index = 0; index < hosts.length; index += 1) {
      if (hosts[index]._atgV4ReorderResultController) return hosts[index]._atgV4ReorderResultController;
    }
    return null;
  }
  function focusAction(delta) {
    var back = currentBackController();
    if (back) return back.moveResult(delta);
    var front = currentFrontController();
    return front ? front.focus(delta) : false;
  }
  function moveAction(delta) {
    var front = currentFrontController();
    return front ? front.move(delta) : false;
  }
  function registerGlobalAction(name, handler) {
    var interactions = root.AnkiTemplate;
    if (!interactions || typeof interactions.registerGlobalAction !== "function") return false;
    return interactions.registerGlobalAction(name, handler);
  }
  registerGlobalAction("reorder.item_focus_previous", function () { return focusAction(-1); });
  registerGlobalAction("reorder.item_focus_next", function () { return focusAction(1); });
  registerGlobalAction("reorder.item_move_up", function () { return moveAction(-1); });
  registerGlobalAction("reorder.item_move_down", function () { return moveAction(1); });

  function initializeFront(host) {
    var config = readConfig(host);
    var mount = host.querySelector("[data-atg-v4-reorder-mount]");
    if (!config || !mount) {
      if (mount) showMessage(mount, "Reorder configuration error", "The embedded configuration could not be read.");
      return;
    }
    var environment = makeEnvironment(host, config);
    var parsed = parseData(config, environment.raw);
    if (!parsed.valid) {
      showMessage(mount, "Reorder data error", parsed.errors.map(function (entry) {
        return entry.message;
      }).join(" "));
      warn("V4_REORDER_DATA_INVALID", parsed.errors[0].message, { task: config.id });
      return;
    }
    var started = begin(parsed, environment.identity, environment.context);
    if (!started.ok || !started.persisted) {
      showMessage(mount, "Could not start Reorder",
        "Anki storage is unavailable or the attempt could not be saved. The exercise was not started.");
      return;
    }
    var controller = createController(started.state, started.key, null, function (nextController) {
      renderFront(nextController, mount);
    });
    if (!controller.valid) {
      showMessage(mount, "Reorder state error", controller.error);
      return;
    }
    host._atgV4ReorderController = controller;
    renderFront(controller, mount);
  }

  function initializeBack(host) {
    var config = readConfig(host);
    var mount = host.querySelector("[data-atg-v4-reorder-result-mount]");
    if (!config || !mount) {
      if (mount) showMessage(mount, "Reorder result error", "The embedded configuration could not be read.");
      return;
    }
    var environment = makeEnvironment(host, config);
    var restored = restore(environment.identity, environment.context);
    if (!restored.ok) {
      showMessage(mount, "Reorder attempt unavailable",
        "The original attempt could not be restored (" + restored.reason + ").");
      return;
    }
    var evaluation = evaluateAttempt(restored.state);
    if (!evaluation.valid) {
      showMessage(mount, "Reorder result error", evaluation.errors[0].message);
      return;
    }
    host._atgV4ReorderResultController = renderBack(mount, evaluation);
  }

  function initialize(scope) {
    if (!scope || typeof scope.querySelectorAll !== "function") return;
    Array.prototype.forEach.call(scope.querySelectorAll("[data-atg-v4-reorder]"), initializeFront);
    Array.prototype.forEach.call(scope.querySelectorAll("[data-atg-v4-reorder-result]"), initializeBack);
  }

  api.parseData = parseData;
  api.compareNumbers = compareNumbers;
  api.shuffleIds = shuffleIds;
  api.validateAttempt = validateAttempt;
  api.createAttempt = createAttempt;
  api.select = select;
  api.moveTo = moveTo;
  api.evaluate = evaluateAttempt;
  api.storageKey = storageKey;
  api.save = save;
  api.load = load;
  api.remove = remove;
  api.begin = begin;
  api.restore = restore;
  api.createController = createController;
  api.createResultController = createResultController;
  api.initialize = initialize;

  if (root.document) {
    if (root.document.readyState === "loading" &&
        typeof root.document.addEventListener === "function") {
      root.document.addEventListener("DOMContentLoaded", function () {
        initialize(root.document);
      }, { once: true });
    } else {
      initialize(root.document);
    }
  }
}(typeof window !== "undefined" ? window : globalThis));
