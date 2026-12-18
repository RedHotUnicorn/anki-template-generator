/* Sequence drag-reorder interface and semantic User Action handlers. */
(function (root) {
  "use strict";

  var api = root.AnkiTemplateSequenceUi = root.AnkiTemplateSequenceUi || {};
  var sequenceApi = root.AnkiTemplateSequence;
  var stateApi = root.AnkiTemplateSequenceState;
  var controllers = [];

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
        targetIndex: controller.getIndex(),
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

      var rows = list.querySelectorAll("[data-atg-sequence-item]");
      var targetIndex = 0;
      for (var index = 0; index < rows.length; index += 1) {
        var rowId = rows[index].getAttribute("data-atg-sequence-item");
        if (rowId === itemId) continue;
        var rect = rows[index].getBoundingClientRect();
        var midpoint = rect.top + rect.height / 2;
        if (event.clientY > midpoint) targetIndex += 1;
        rows[index].classList.remove("is-drop-target");
      }
      drag.targetIndex = Math.max(0, Math.min(targetIndex, rows.length - 1));
      var remaining = Array.prototype.filter.call(rows, function (row) {
        return row.getAttribute("data-atg-sequence-item") !== itemId;
      });
      if (remaining[drag.targetIndex]) {
        remaining[drag.targetIndex].classList.add("is-drop-target");
      }
    });

    function finish(event, cancelled) {
      if (!drag) return;
      if (!cancelled && drag.moved) {
        controller.moveTo(itemId, drag.targetIndex);
      } else {
        controller.select(itemId);
      }
      drag = null;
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
    });
    mount.appendChild(rows);
  }

  function renderFrontController(controller, mount) {
    renderFront(controller, mount);
  }

  function currentFrontController() {
    if (!root.document) return null;
    var cardRoot = root.document.querySelector(".anki-component-card--front");
    if (!cardRoot) return null;
    for (var index = controllers.length - 1; index >= 0; index -= 1) {
      var entry = controllers[index];
      if (entry.host.closest(".anki-component-card") === cardRoot) {
        return entry.controller;
      }
    }
    return null;
  }

  function focusAction(delta) {
    var controller = currentFrontController();
    return controller ? controller.focus(delta) : false;
  }

  function moveAction(delta) {
    var controller = currentFrontController();
    return controller ? controller.move(delta) : false;
  }

  function registerGlobalAction(name, handler) {
    var interactions = root.AnkiTemplate;
    if (!interactions) return;
    if (typeof interactions.registerGlobalAction === "function") {
      interactions.registerGlobalAction(name, handler);
    } else if (interactions._globalActions) {
      interactions._globalActions[name] = handler;
    }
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
    controllers.push({ host: host, controller: controller });
    renderFrontController(controller, mount);
  }

  function readConfig(host) {
    try {
      return JSON.parse(host.getAttribute("data-atg-sequence-config") || "{}");
    } catch (error) {
      return null;
    }
  }

  function initialize() {
    if (!root.document || !sequenceApi || !stateApi) return;
    root.document.querySelectorAll("[data-atg-sequence]").forEach(initializeFront);
    root.document.querySelectorAll("[data-atg-sequence-reveal]").forEach(function (host) {
      renderBack(host, readConfig(host));
    });
  }

  api.createController = createController;
  api.initialize = initialize;
  initialize();
})(typeof window !== "undefined" ? window : globalThis);
