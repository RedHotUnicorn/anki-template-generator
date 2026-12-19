/* Sequence drag-reorder interface and semantic User Action handlers. */
(function (root) {
  "use strict";

  var api = root.AnkiTemplateSequenceUi = root.AnkiTemplateSequenceUi || {};
  var sequenceApi = root.AnkiTemplateSequence;
  var stateApi = root.AnkiTemplateSequenceState;
  var EDGE_SCROLL_ZONE = 56;
  var EDGE_SCROLL_MAX_STEP = 10;
  function clone(value) {
    return JSON.parse(JSON.stringify(value));
  }

  function makeElement(doc, tag, className, text) {
    var node = doc.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function makeButton(doc, label, className, handler) {
    var button = makeElement(doc, "button", className, label);
    button.type = "button";
    button.addEventListener("click", handler);
    return button;
  }

  function clear(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function createController(initialState, key, storage, onChange) {
    var checked = stateApi.validate(initialState);
    if (!checked.valid) {
      return { valid: false, error: checked.errors[0].message };
    }
    var state = clone(initialState);

    function persist(next, silent) {
      var saved = key ? stateApi.save(key, next, storage) : { ok: false };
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
        var changed = stateApi.select(state, itemId);
        if (!changed.valid) return false;
        if (changed.state.selectedId === state.selectedId) return true;
        return persist(changed.state, silent === true);
      },
      focus: function (delta) {
        if (delta !== -1 && delta !== 1) return false;
        var index = state.orderIds.indexOf(state.selectedId);
        var target = index + delta;
        if (target < 0 || target >= state.orderIds.length) return false;
        var changed = stateApi.select(state, state.orderIds[target]);
        return changed.valid && persist(changed.state, false);
      },
      move: function (delta) {
        if (delta !== -1 && delta !== 1) return false;
        var index = state.orderIds.indexOf(state.selectedId);
        var target = index + delta;
        if (index < 0 || target < 0 || target >= state.orderIds.length) return false;
        return controller.moveTo(state.selectedId, target);
      },
      moveTo: function (itemId, targetIndex) {
        var changed = stateApi.moveTo(state, itemId, targetIndex);
        if (!changed.valid) return false;
        if (changed.state.orderIds.every(function (id, index) {
          return id === state.orderIds[index];
        })) {
          if (changed.state.selectedId !== state.selectedId) {
            return persist(changed.state, false);
          }
          return false;
        }
        return persist(changed.state, false);
      }
    };
    return controller;
  }

  function fieldCarriers(host) {
    var fieldNode = host.querySelector("[data-atg-sequence-field]");
    var cardType = host.querySelector("[data-atg-sequence-card-type]");
    return {
      field: fieldNode ? fieldNode.value || "" : "",
      cardType: cardType ? cardType.value || "" : ""
    };
  }

  function readConfig(host) {
    try {
      return JSON.parse(host.getAttribute("data-atg-sequence-config") || "{}");
    } catch (error) {
      return null;
    }
  }

  function makeEnvironment(host, config) {
    var carrier = fieldCarriers(host);
    var context = {
      version: 1,
      activity: config,
      field: carrier.field,
      cardType: carrier.cardType
    };
    var cardRoot = host.closest(".anki-component-card");
    var scope = "";
    if (cardRoot && cardRoot.className) {
      scope = String(cardRoot.className).split(/\s+/).filter(function (name) {
        return name.indexOf("atg-scope-") === 0;
      })[0] || "";
    }
    var contextHash = stateApi.signature(context);
    return {
      raw: carrier.field,
      context: context,
      identity: {
        cardId: (scope || "atg-sequence") + ":" + contextHash,
        activityId: config.id
      }
    };
  }

  function showMessage(mount, title, detail) {
    clear(mount);
    var doc = mount.ownerDocument;
    var panel = makeElement(doc, "section", "atg-sequence__message");
    panel.appendChild(makeElement(doc, "h3", "", title));
    if (detail) panel.appendChild(makeElement(doc, "p", "", detail));
    mount.appendChild(panel);
  }

  function updateSelectedRows(list, selectedId) {
    var rows = list.querySelectorAll("[data-atg-sequence-item]");
    for (var index = 0; index < rows.length; index += 1) {
      var selected = rows[index].getAttribute("data-atg-sequence-item") === selectedId;
      rows[index].classList.toggle("is-selected", selected);
      rows[index].setAttribute("aria-current", selected ? "true" : "false");
      var value = rows[index].querySelector(".atg-sequence__value");
      if (value) {
        value.classList.toggle("is-selected", selected);
        value.setAttribute("aria-pressed", selected ? "true" : "false");
      }
    }
  }

  function clearDragIndicators(list) {
    var rows = list.querySelectorAll("[data-atg-sequence-item]");
    for (var index = 0; index < rows.length; index += 1) {
      rows[index].classList.remove("is-dragging", "is-drop-target");
    }
  }

  function findScrollableAncestor(list) {
    var doc = list.ownerDocument || root.document;
    var node = list;
    while (node) {
      var isDocumentRoot = doc && (node === doc.body || node === doc.documentElement);
      if (!isDocumentRoot) {
        var overflowY = "";
        if (typeof root.getComputedStyle === "function") {
          try {
            var style = root.getComputedStyle(node);
            overflowY = style && style.overflowY || "";
          } catch (error) {}
        }
        if ((overflowY === "auto" || overflowY === "scroll" || overflowY === "overlay") &&
            node.scrollHeight > node.clientHeight + 1) {
          return node;
        }
      }
      if (doc && node === doc.documentElement) break;
      node = node.parentNode;
    }
    return null;
  }

  function getPageScrollTop(doc) {
    if (typeof root.pageYOffset === "number") return root.pageYOffset;
    if (typeof root.scrollY === "number") return root.scrollY;
    var scrollingElement = doc &&
      (doc.scrollingElement || doc.documentElement || doc.body);
    return scrollingElement ? Number(scrollingElement.scrollTop) || 0 : 0;
  }

  function getScrollTop(target, doc) {
    return target ? Number(target.scrollTop) || 0 : getPageScrollTop(doc);
  }

  function getScrollBounds(target, doc) {
    if (target && typeof target.getBoundingClientRect === "function") {
      var rect = target.getBoundingClientRect();
      return {
        top: rect.top,
        bottom: typeof rect.bottom === "number"
          ? rect.bottom
          : rect.top + (target.clientHeight || 0)
      };
    }
    var height = Number(root.innerHeight) ||
      (doc && doc.documentElement && doc.documentElement.clientHeight) ||
      (doc && doc.body && doc.body.clientHeight) || 0;
    return { top: 0, bottom: height };
  }

  function getEdgeScrollDelta(target, clientY, doc) {
    var bounds = getScrollBounds(target, doc);
    if (bounds.bottom <= bounds.top) return 0;

    var distanceFromTop = clientY - bounds.top;
    if (distanceFromTop < EDGE_SCROLL_ZONE) {
      var topStrength = Math.min(1, (EDGE_SCROLL_ZONE - distanceFromTop) / EDGE_SCROLL_ZONE);
      return -Math.max(1, Math.ceil(EDGE_SCROLL_MAX_STEP * topStrength));
    }

    var distanceFromBottom = bounds.bottom - clientY;
    if (distanceFromBottom < EDGE_SCROLL_ZONE) {
      var bottomStrength = Math.min(1, (EDGE_SCROLL_ZONE - distanceFromBottom) / EDGE_SCROLL_ZONE);
      return Math.max(1, Math.ceil(EDGE_SCROLL_MAX_STEP * bottomStrength));
    }
    return 0;
  }

  function scrollBy(target, delta, doc) {
    if (target) {
      target.scrollTop = (Number(target.scrollTop) || 0) + delta;
      return;
    }

    var before = getPageScrollTop(doc);
    if (typeof root.scrollBy === "function") {
      root.scrollBy(0, delta);
    }
    if (Math.abs(getPageScrollTop(doc) - before) < 0.5) {
      var scrollingElement = doc &&
        (doc.scrollingElement || doc.documentElement || doc.body);
      if (scrollingElement) {
        scrollingElement.scrollTop = (Number(scrollingElement.scrollTop) || 0) + delta;
      }
    }
  }

  function updateDropTarget(list, drag, itemId) {
    var rows = list.querySelectorAll("[data-atg-sequence-item]");
    var targetIndex = 0;
    for (var index = 0; index < rows.length; index += 1) {
      var rowId = rows[index].getAttribute("data-atg-sequence-item");
      if (rowId === itemId) continue;
      var rect = rows[index].getBoundingClientRect();
      var midpoint = rect.top + rect.height / 2;
      if (drag.clientY > midpoint) targetIndex += 1;
      rows[index].classList.remove("is-drop-target");
    }
    drag.targetIndex = Math.max(0, Math.min(targetIndex, rows.length - 1));
    var remaining = Array.prototype.filter.call(rows, function (row) {
      return row.getAttribute("data-atg-sequence-item") !== itemId;
    });
    if (remaining[drag.targetIndex]) {
      remaining[drag.targetIndex].classList.add("is-drop-target");
    }
  }

  function stopEdgeAutoScroll(drag) {
    if (drag.scrollFrame !== null &&
        typeof root.cancelAnimationFrame === "function") {
      root.cancelAnimationFrame(drag.scrollFrame);
    }
    drag.scrollFrame = null;
  }

  function scheduleEdgeAutoScroll(drag, list, itemId) {
    if (!drag.active || !drag.moved ||
        typeof root.requestAnimationFrame !== "function") return;

    var doc = list.ownerDocument || root.document;
    if (!getEdgeScrollDelta(drag.scrollTarget, drag.clientY, doc)) {
      stopEdgeAutoScroll(drag);
      return;
    }
    if (drag.scrollFrame !== null) return;

    function tick() {
      drag.scrollFrame = null;
      if (!drag.active || !drag.moved) return;

      var delta = getEdgeScrollDelta(drag.scrollTarget, drag.clientY, doc);
      if (!delta) return;

      var before = getScrollTop(drag.scrollTarget, doc);
      scrollBy(drag.scrollTarget, delta, doc);
      var after = getScrollTop(drag.scrollTarget, doc);
      if (Math.abs(after - before) < 0.5) return;

      updateDropTarget(list, drag, itemId);
      drag.scrollFrame = root.requestAnimationFrame(tick);
    }

    drag.scrollFrame = root.requestAnimationFrame(tick);
  }

  function bindDrag(handle, list, controller, itemId) {
    var drag = null;

    handle.addEventListener("pointerdown", function (event) {
      if (event.isPrimary === false || (event.button !== undefined && event.button !== 0)) return;
      if (event.cancelable) event.preventDefault();
      controller.select(itemId, true);
      updateSelectedRows(list, itemId);
      drag = {
        pointerId: event.pointerId,
        startY: event.clientY,
        clientY: event.clientY,
        targetIndex: controller.getIndex(),
        row: handle.parentNode,
        scrollTarget: findScrollableAncestor(list),
        scrollFrame: null,
        active: true,
        moved: false
      };
      if (typeof handle.setPointerCapture === "function" &&
          event.pointerId !== undefined) {
        try { handle.setPointerCapture(event.pointerId); } catch (error) {}
      }
    });

    handle.addEventListener("pointermove", function (event) {
      if (!drag || (drag.pointerId !== undefined &&
          event.pointerId !== undefined && drag.pointerId !== event.pointerId)) return;
      if (!drag.moved && Math.abs(event.clientY - drag.startY) < 5) return;
      drag.moved = true;
      drag.clientY = event.clientY;
      if (drag.row) drag.row.classList.add("is-dragging");

      updateDropTarget(list, drag, itemId);
      scheduleEdgeAutoScroll(drag, list, itemId);
    });

    function finish(event, cancelled) {
      if (!drag) return;
      var completedDrag = drag;
      drag = null;
      completedDrag.active = false;
      stopEdgeAutoScroll(completedDrag);
      clearDragIndicators(list);
      if (!cancelled && completedDrag.moved) {
        controller.moveTo(itemId, completedDrag.targetIndex);
      } else {
        controller.select(itemId);
      }
    }

    handle.addEventListener("pointerup", function (event) {
      finish(event, false);
    });
    handle.addEventListener("pointercancel", function (event) {
      finish(event, true);
    });
    handle.addEventListener("lostpointercapture", function (event) {
      finish(event, true);
    });
  }

  function itemMap(state) {
    var result = Object.create(null);
    state.items.forEach(function (item) { result[item.id] = item; });
    return result;
  }

  function renderFront(controller, mount) {
    clear(mount);
    var doc = mount.ownerDocument;
    var state = controller.getState();
    var items = itemMap(state);

    var header = makeElement(doc, "header", "atg-sequence__header");
    header.appendChild(makeElement(doc, "div", "atg-sequence__title", "Arrange the items"));
    header.appendChild(makeElement(
      doc, "div", "atg-sequence__counter", state.orderIds.length + " items"
    ));
    mount.appendChild(header);
    mount.appendChild(makeElement(
      doc, "p", "atg-sequence__instruction",
      "Select an item, then drag its handle to change its position."
    ));

    var list = makeElement(doc, "ol", "atg-sequence__list");
    list.setAttribute("aria-label", "Items to arrange");
    state.orderIds.forEach(function (id, index) {
      var item = items[id];
      var selected = id === state.selectedId;
      var row = makeElement(
        doc, "li",
        "atg-sequence__row" + (selected ? " is-selected" : "")
      );
      row.setAttribute("data-atg-sequence-item", id);
      row.setAttribute("aria-current", selected ? "true" : "false");

      var handle = makeButton(
        doc, "⠿", "atg-sequence__handle",
        function () { controller.select(id); }
      );
      handle.setAttribute("aria-label", "Drag to move " + item.display);
      handle.setAttribute("title", "Drag to reorder");
      bindDrag(handle, list, controller, id);

      var value = makeButton(
        doc, item.display,
        "atg-sequence__value" + (selected ? " is-selected" : ""),
        function () { controller.select(id); }
      );
      value.setAttribute("aria-pressed", selected ? "true" : "false");
      row.appendChild(handle);
      row.appendChild(value);
      list.appendChild(row);
    });
    mount.appendChild(list);
  }


  // Keep the focused Back result visible above AnkiMobile's native answer bar.
  var RESULT_SCROLL_BOTTOM_INSET = 96;

  function scrollFocusedElementIntoView(element, bottomInset) {
    if (!element || typeof element.scrollIntoView !== "function") return;
    if (typeof element.getBoundingClientRect !== "function") {
      element.scrollIntoView(false);
      return;
    }

    var rect = element.getBoundingClientRect();
    var top = Number(rect.top) || 0;
    var bottom = typeof rect.bottom === "number"
      ? rect.bottom
      : top + (Number(rect.height) || 0);
    var doc = element.ownerDocument || root.document;
    var viewportHeight = Number(root.innerHeight) ||
      (doc && doc.documentElement && Number(doc.documentElement.clientHeight)) || 0;
    var inset = Math.max(0, Number(bottomInset) || 0);

    if (!viewportHeight) {
      element.scrollIntoView(false);
    } else if (top < 0) {
      element.scrollIntoView(true);
    } else {
      var usableBottom = Math.max(0, viewportHeight - inset);
      if (bottom > usableBottom) {
        var offset = bottom - usableBottom;
        if (inset > 0 && typeof root.scrollBy === "function") {
          root.scrollBy(0, offset);
        } else {
          element.scrollIntoView(false);
        }
      }
    }
  }

  function createResultController(panels, options) {
    var resultPanels = Array.isArray(panels) ? panels.slice() : [];
    var bottomInset = options && Number(options.bottomInset) || 0;
    var resultIndex = -1;

    function setFocus(nextIndex) {
      resultIndex = nextIndex;
      resultPanels.forEach(function (panel, index) {
        var classes = String(panel.className || "").split(/\s+/).filter(Boolean)
          .filter(function (name) { return name !== "is-focused"; });
        if (index === resultIndex) classes.push("is-focused");
        panel.className = classes.join(" ");
        if (typeof panel.setAttribute === "function") {
          panel.setAttribute("aria-current", index === resultIndex ? "true" : "false");
        }
      });
      scrollFocusedElementIntoView(resultPanels[resultIndex], bottomInset);
    }

    function moveResult(delta) {
      if ((delta !== -1 && delta !== 1) || !resultPanels.length) return false;
      var next = resultIndex < 0
        ? (delta > 0 ? 0 : resultPanels.length - 1)
        : resultIndex + delta;
      if (next < 0 || next >= resultPanels.length) return false;
      setFocus(next);
      return true;
    }

    if (resultPanels.length) setFocus(0);
    return {
      valid: resultPanels.length > 0,
      moveResult: moveResult,
      getIndex: function () { return resultIndex; }
    };
  }

  function renderBack(host, config) {
    var mount = host.querySelector("[data-atg-sequence-mount]");
    if (!config || !mount) {
      if (mount) showMessage(mount, "Sequence configuration error", "The embedded configuration could not be read.");
      return;
    }
    var environment = makeEnvironment(host, config);
    var restored = stateApi.restore(environment.identity, environment.context);
    if (!restored.ok) {
      showMessage(
        mount,
        "Sequence attempt could not be restored",
        "Reason: " + restored.reason + ". Return to the card front and start a new attempt."
      );
      return;
    }
    var evaluated = stateApi.evaluate(restored.state);
    if (!evaluated.valid) {
      showMessage(mount, "Sequence result error", evaluated.errors.map(function (entry) {
        return entry.message;
      }).join(" "));
      return;
    }

    clear(mount);
    var doc = mount.ownerDocument;
    var summary = makeElement(doc, "section", "atg-sequence__summary");
    summary.appendChild(makeElement(
      doc, "h2", "", evaluated.allCorrect ? "Correct order" : "Order checked"
    ));
    summary.appendChild(makeElement(
      doc, "p", "",
      evaluated.summary.correctPositions + " / " + evaluated.summary.totalPositions +
      " positions correct"
    ));
    mount.appendChild(summary);

    var rows = makeElement(doc, "ol", "atg-sequence__results");
    var resultPanels = [];
    evaluated.positions.forEach(function (result) {
      var row = makeElement(
        doc, "li",
        "atg-sequence__result" +
          (result.status === "correct" ? " is-correct" : " is-incorrect")
      );
      row.appendChild(makeElement(doc, "span", "atg-sequence__position", result.position));
      var pair = makeElement(doc, "div", "atg-sequence__comparison");
      var submitted = makeElement(doc, "div", "atg-sequence__answer");
      submitted.appendChild(makeElement(doc, "strong", "", "Your item"));
      submitted.appendChild(makeElement(doc, "span", "", result.submittedDisplay));
      var expected = makeElement(doc, "div", "atg-sequence__answer");
      expected.appendChild(makeElement(doc, "strong", "", "Correct item"));
      expected.appendChild(makeElement(doc, "span", "", result.expectedDisplay));
      pair.appendChild(submitted);
      pair.appendChild(expected);
      row.appendChild(pair);
      row.appendChild(makeElement(
        doc, "span", "atg-sequence__status",
        result.status === "correct" ? "✓" : "×"
      ));
      rows.appendChild(row);
      resultPanels.push(row);
    });
    mount.appendChild(rows);

    // Reserve document height so the final focused result can clear AnkiMobile's Bottom Bar.
    var scrollClearance = makeElement(doc, "div", "atg-sequence__result-scroll-clearance");
    scrollClearance.setAttribute("aria-hidden", "true");
    mount.appendChild(scrollClearance);

    var resultsController = createResultController(resultPanels, {
      bottomInset: RESULT_SCROLL_BOTTOM_INSET
    });
    if (resultsController.valid) host._atgSequenceResultsController = resultsController;
    mount.setAttribute("data-atg-sequence-view", "results");
  }

  function renderFrontController(controller, mount) {
    renderFront(controller, mount);
  }

  function currentFrontController() {
    if (!root.document) return null;
    var cardRoot = root.document.querySelector(".anki-component-card--front");
    if (!cardRoot || typeof cardRoot.querySelector !== "function") return null;
    var host = cardRoot.querySelector("[data-atg-sequence]");
    return host && host._atgSequenceController || null;
  }

  function currentBackResultController() {
    if (!root.document) return null;
    var cardRoot = root.document.querySelector(".anki-component-card--back");
    if (!cardRoot || typeof cardRoot.querySelectorAll !== "function") return null;
    var hosts = cardRoot.querySelectorAll("[data-atg-sequence-reveal]");
    for (var index = 0; index < hosts.length; index += 1) {
      if (hosts[index]._atgSequenceResultsController) {
        return hosts[index]._atgSequenceResultsController;
      }
    }
    return null;
  }

  // The same focus actions navigate rows on Front and result panels on Back.
  function focusAction(delta) {
    var backController = currentBackResultController();
    if (backController) return backController.moveResult(delta);
    var controller = currentFrontController();
    return controller ? controller.focus(delta) : false;
  }

  function moveAction(delta) {
    var controller = currentFrontController();
    return controller ? controller.move(delta) : false;
  }

  function registerGlobalAction(name, handler) {
    var interactions = root.AnkiTemplate;
    if (!interactions || typeof interactions.registerGlobalAction !== "function") {
      return false;
    }
    return interactions.registerGlobalAction(name, handler);
  }

  registerGlobalAction("sequence.item_focus_previous", function () {
    return focusAction(-1);
  });
  registerGlobalAction("sequence.item_focus_next", function () {
    return focusAction(1);
  });
  registerGlobalAction("sequence.item_move_up", function () {
    return moveAction(-1);
  });
  registerGlobalAction("sequence.item_move_down", function () {
    return moveAction(1);
  });

  function initializeFront(host) {
    var config = readConfig(host);
    var mount = host.querySelector("[data-atg-sequence-mount]");
    if (!config || !mount) {
      if (mount) showMessage(mount, "Sequence configuration error", "The embedded configuration could not be read.");
      return;
    }
    var environment = makeEnvironment(host, config);
    var parsed = sequenceApi.parse(environment.raw, config);
    if (!parsed.valid) {
      showMessage(mount, "Sequence data error", parsed.errors.map(function (entry) {
        return entry.message;
      }).join(" "));
      return;
    }
    var started = stateApi.begin(parsed, environment.identity, environment.context);
    if (!started.ok || !started.persisted) {
      showMessage(
        mount,
        "Could not start Sequence",
        "Anki storage is unavailable or the attempt could not be saved. The exercise was not started."
      );
      return;
    }
    var controller = createController(started.state, started.key, null, function (nextController) {
      renderFrontController(nextController, mount);
    });
    if (!controller.valid) {
      showMessage(mount, "Sequence state error", controller.error);
      return;
    }
    host._atgSequenceController = controller;
    renderFrontController(controller, mount);
  }

  function initialize() {
    if (!root.document || !sequenceApi || !stateApi) return;
    root.document.querySelectorAll("[data-atg-sequence]").forEach(initializeFront);
    root.document.querySelectorAll("[data-atg-sequence-reveal]").forEach(function (host) {
      renderBack(host, readConfig(host));
    });
  }

  api.createController = createController;
  api.createResultController = createResultController;
  api.initialize = initialize;
  initialize();
})(typeof window !== "undefined" ? window : globalThis);
