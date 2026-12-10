
(function () {
  window.AnkiTemplate = window.AnkiTemplate || {};
  var bindings = window.AnkiTemplate._bindings;
  if (!bindings) {
    bindings = new WeakMap();
    window.AnkiTemplate._bindings = bindings;
  }
  window.AnkiTemplate.bindOnce = function (element, eventName, key, handler, options) {
    if (!element || typeof handler !== "function") return;
    var elementBindings = bindings.get(element);
    if (!elementBindings) {
      elementBindings = new Set();
      bindings.set(element, elementBindings);
    }
    var bindingKey = eventName + ":" + key;
    if (elementBindings.has(bindingKey)) return;
    elementBindings.add(bindingKey);
    element.addEventListener(eventName, handler, options);
  };
})();

(function () {
  function splitFieldValue(value, separator) {
    var input = String(value);
    if (!separator) {
      var single = input.trim();
      return single ? [single] : [];
    }

    var items = [];
    var current = "";
    var index = 0;
    while (index < input.length) {
      if (input.charAt(index) === "\\") {
        if (input.slice(index + 1, index + 1 + separator.length) === separator) {
          current += separator;
          index += separator.length + 1;
        } else if (input.charAt(index + 1) === "\\") {
          current += "\\";
          index += 2;
        } else {
          current += "\\";
          index += 1;
        }
      } else if (input.slice(index, index + separator.length) === separator) {
        items.push(current.trim());
        current = "";
        index += separator.length;
      } else {
        current += input.charAt(index);
        index += 1;
      }
    }
    items.push(current.trim());
    return items.filter(function (item) { return item.length > 0; });
  }

  function warn(message) {
    if (window.console && typeof window.console.warn === "function") {
      window.console.warn(message);
    }
  }

  function renderFieldLists(root) {
    root.querySelectorAll("[data-anki-list]").forEach(function (container) {
      if (container.getAttribute("data-anki-list-processed") !== "true") {
        var itemMode = container.getAttribute("data-item-mode") || "text";
        if (itemMode !== "text" && itemMode !== "html") {
          warn("Unknown data-item-mode; rendering list items as text.");
          itemMode = "text";
        }

        var separator = container.getAttribute("data-separator");
        if (separator === null) separator = "|";
        if (separator === "") warn("Empty data-separator treats the field as one item.");
        var source = itemMode === "html" ? container.innerHTML : container.textContent;
        var items = splitFieldValue(source, separator);
        var displayMode = container.getAttribute("data-display-mode");
        var legacyOverflow = container.getAttribute("data-overflow") || "all";
        if (displayMode === null) {
          displayMode = legacyOverflow === "hide" ? "limit" : legacyOverflow;
        }
        if (["all", "limit", "expand", "step"].indexOf(displayMode) === -1) {
          warn("Unknown list display mode; showing all list items.");
          displayMode = "all";
        }

        var countText = container.getAttribute("data-display-count");
        if (countText === null) countText = container.getAttribute("data-max-items");
        var displayCount = Number(countText);
        if ((displayMode === "limit" || displayMode === "expand") &&
            (!/^[1-9][0-9]*$/.test(countText || "") || !isFinite(displayCount))) {
          warn("A positive display count is required for limit and expand; showing all list items.");
          displayMode = "all";
        }

        var itemStyle = container.getAttribute("data-item-style") || "default";
        if (!/^[A-Za-z0-9_-]+$/.test(itemStyle)) {
          warn("Invalid data-item-style; using the default item style.");
          itemStyle = "default";
        }

        var list = document.createElement("ul");
        list.className = "anki-field-list__items";
        var visibleCount = displayMode === "all" || displayMode === "step"
          ? items.length
          : Math.min(displayCount, items.length);
        var itemCount = displayMode === "limit" ? visibleCount : items.length;
        for (var index = 0; index < itemCount; index += 1) {
          var item = document.createElement("li");
          item.className = "anki-field-list__item anki-field-list__item--" + itemStyle;
          if (itemMode === "html") {
            item.innerHTML = items[index];
          } else {
            item.textContent = items[index];
          }
          item.hidden = (displayMode === "expand" && index >= visibleCount) ||
            (displayMode === "step" && index !== 0);
          list.appendChild(item);
        }

        while (container.firstChild) container.removeChild(container.firstChild);
        container.appendChild(list);
        if (displayMode === "expand" && items.length > visibleCount) {
          var button = document.createElement("button");
          button.type = "button";
          button.className = "anki-field-list__toggle";
          button.setAttribute("data-anki-list-toggle", "");
          button.setAttribute("aria-expanded", "false");
          button.setAttribute("aria-label", "Show all list items");
          button.textContent = "Show more";
          container.appendChild(button);
        }
        if (displayMode === "step") {
          container.setAttribute("data-step-index", items.length ? "0" : "-1");
          var navigation = document.createElement("div");
          navigation.className = "anki-field-list__step-navigation";
          navigation.setAttribute("data-anki-list-step-navigation", "");

          var previous = document.createElement("button");
          previous.type = "button";
          previous.className = "anki-field-list__step-button anki-field-list__step-button--previous";
          previous.setAttribute("data-anki-list-step-previous", "");
          previous.setAttribute(
            "aria-label",
            "Previous " + (container.getAttribute("data-item-label") || "item").toLowerCase()
          );
          previous.textContent = "Previous";
          navigation.appendChild(previous);

          var position = document.createElement("span");
          position.className = "anki-field-list__step-position";
          position.setAttribute("data-anki-list-step-position", "");
          position.setAttribute("role", "status");
          position.setAttribute("aria-live", "polite");
          navigation.appendChild(position);

          var next = document.createElement("button");
          next.type = "button";
          next.className = "anki-field-list__step-button anki-field-list__step-button--next";
          next.setAttribute("data-anki-list-step-next", "");
          next.setAttribute(
            "aria-label",
            "Next " + (container.getAttribute("data-item-label") || "item").toLowerCase()
          );
          next.textContent = "Next";
          navigation.appendChild(next);
          container.appendChild(navigation);
        }
        container.setAttribute("data-anki-list-processed", "true");
      }

      var toggle = container.querySelector("[data-anki-list-toggle]");
      if (toggle) {
        var renderedList = container.querySelector(".anki-field-list__items");
        var hiddenAfterText = container.getAttribute("data-display-count");
        if (hiddenAfterText === null) hiddenAfterText = container.getAttribute("data-max-items");
        var hiddenAfter = Number(hiddenAfterText);
        window.AnkiTemplate.bindOnce(
          toggle,
          "click",
          "anki-field-list-toggle",
          function () {
            var expanded = toggle.getAttribute("aria-expanded") === "true";
            Array.prototype.forEach.call(renderedList.children, function (item, index) {
              if (index >= hiddenAfter) item.hidden = expanded;
            });
            toggle.setAttribute("aria-expanded", String(!expanded));
            toggle.textContent = expanded ? "Show more" : "Show less";
            toggle.setAttribute("aria-label", expanded ? "Show all list items" : "Show fewer list items");
          }
        );
      }

      var navigation = container.querySelector("[data-anki-list-step-navigation]");
      if (navigation) {
        var stepItems = container.querySelector(".anki-field-list__items").children;
        var previousButton = navigation.querySelector("[data-anki-list-step-previous]");
        var nextButton = navigation.querySelector("[data-anki-list-step-next]");
        var position = navigation.querySelector("[data-anki-list-step-position]");
        function updateStep(nextIndex) {
          var current = stepItems.length
            ? Math.max(0, Math.min(stepItems.length - 1, nextIndex))
            : -1;
          container.setAttribute("data-step-index", String(current));
          Array.prototype.forEach.call(stepItems, function (item, index) {
            item.hidden = index !== current;
          });
          previousButton.disabled = current <= 0;
          nextButton.disabled = current < 0 || current >= stepItems.length - 1;
          previousButton.setAttribute("aria-disabled", String(previousButton.disabled));
          nextButton.setAttribute("aria-disabled", String(nextButton.disabled));
          var itemLabel = container.getAttribute("data-item-label") || "Item";
          position.textContent = current < 0
            ? "0 / 0"
            : itemLabel + " " + (current + 1) + " / " + stepItems.length;
        }
        updateStep(Number(container.getAttribute("data-step-index")) || 0);
        window.AnkiTemplate.bindOnce(
          previousButton,
          "click",
          "anki-field-list-step-previous",
          function () {
            updateStep(Number(container.getAttribute("data-step-index")) - 1);
          }
        );
        window.AnkiTemplate.bindOnce(
          nextButton,
          "click",
          "anki-field-list-step-next",
          function () {
            updateStep(Number(container.getAttribute("data-step-index")) + 1);
          }
        );
        window.AnkiTemplate.bindOnce(
          navigation,
          "keydown",
          "anki-field-list-step-keyboard",
          function (event) {
            if (event.key === "ArrowLeft") {
              event.preventDefault();
              updateStep(Number(container.getAttribute("data-step-index")) - 1);
            } else if (event.key === "ArrowRight") {
              event.preventDefault();
              updateStep(Number(container.getAttribute("data-step-index")) + 1);
            }
          }
        );
      }
    });
  }

  window.AnkiTemplate.splitFieldValue = splitFieldValue;
  window.AnkiTemplate.renderFieldLists = renderFieldLists;
  renderFieldLists(document);
})();
