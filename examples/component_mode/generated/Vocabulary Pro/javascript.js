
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
        var overflow = container.getAttribute("data-overflow") || "all";
        if (overflow !== "all" && overflow !== "hide" && overflow !== "expand") {
          warn("Unknown data-overflow; showing all list items.");
          overflow = "all";
        }

        var maxText = container.getAttribute("data-max-items");
        var maxItems = Number(maxText);
        if (overflow !== "all" && (!/^[1-9][0-9]*$/.test(maxText || "") || !isFinite(maxItems))) {
          warn("data-max-items must be a positive integer; showing all list items.");
          overflow = "all";
        }

        var itemStyle = container.getAttribute("data-item-style") || "default";
        if (!/^[A-Za-z0-9_-]+$/.test(itemStyle)) {
          warn("Invalid data-item-style; using the default item style.");
          itemStyle = "default";
        }

        var list = document.createElement("ul");
        list.className = "anki-field-list__items";
        var displayCount = overflow === "all" ? items.length : Math.min(maxItems, items.length);
        var itemCount = overflow === "hide" ? displayCount : items.length;
        for (var index = 0; index < itemCount; index += 1) {
          var item = document.createElement("li");
          item.className = "anki-field-list__item anki-field-list__item--" + itemStyle;
          if (itemMode === "html") {
            item.innerHTML = items[index];
          } else {
            item.textContent = items[index];
          }
          item.hidden = overflow === "expand" && index >= displayCount;
          list.appendChild(item);
        }

        while (container.firstChild) container.removeChild(container.firstChild);
        container.appendChild(list);
        if (overflow === "expand" && items.length > displayCount) {
          var button = document.createElement("button");
          button.type = "button";
          button.className = "anki-field-list__toggle";
          button.setAttribute("data-anki-list-toggle", "");
          button.setAttribute("aria-expanded", "false");
          button.textContent = "Show more";
          container.appendChild(button);
        }
        container.setAttribute("data-anki-list-processed", "true");
      }

      var toggle = container.querySelector("[data-anki-list-toggle]");
      if (toggle) {
        var renderedList = container.querySelector(".anki-field-list__items");
        var hiddenAfter = Number(container.getAttribute("data-max-items"));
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
          }
        );
      }
    });
  }

  window.AnkiTemplate.splitFieldValue = splitFieldValue;
  window.AnkiTemplate.renderFieldLists = renderFieldLists;
  renderFieldLists(document);
})();
