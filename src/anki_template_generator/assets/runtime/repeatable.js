
(function () {
  function readHtmlTag(input, start) {
    if (input.slice(start, start + 4) === "<!--") {
      var commentEnd = input.indexOf("-->", start + 4);
      if (commentEnd === -1) return null;
      return { raw: input.slice(start, commentEnd + 3) };
    }
    var quote = "";
    var end = start + 1;
    for (; end < input.length; end += 1) {
      var character = input.charAt(end);
      if (quote) {
        if (character === quote) quote = "";
      } else if (character === "\"" || character === "'") {
        quote = character;
      } else if (character === ">") {
        break;
      }
    }
    if (end === input.length) return null;
    var raw = input.slice(start, end + 1);
    var match = raw.match(/^<\s*(\/?)\s*([A-Za-z][A-Za-z0-9:-]*)/);
    if (!match) return { raw: raw };
    return {
      raw: raw,
      name: match[2].toLowerCase(),
      closing: Boolean(match[1]),
      selfClosing: /\/\s*>$/.test(raw)
    };
  }

  function closeHtmlTags(tags) {
    var closing = "";
    for (var index = tags.length - 1; index >= 0; index -= 1) {
      closing += "</" + tags[index].name + ">";
    }
    return closing;
  }

  function splitFieldValue(value, separator, preserveHtmlWrappers) {
    var input = String(value);
    if (!separator) {
      var single = input.trim();
      return single ? [single] : [];
    }

    var items = [];
    var current = "";
    var openHtmlTags = [];
    var voidHtmlTags = {
      area: true, base: true, br: true, col: true, embed: true,
      hr: true, img: true, input: true, link: true, meta: true,
      param: true, source: true, track: true, wbr: true
    };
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
        items.push((current + closeHtmlTags(openHtmlTags)).trim());
        current = preserveHtmlWrappers
          ? openHtmlTags.map(function (tag) { return tag.raw; }).join("")
          : "";
        index += separator.length;
      } else if (preserveHtmlWrappers && input.charAt(index) === "<") {
        var tag = readHtmlTag(input, index);
        if (tag) {
          current += tag.raw;
          if (tag.name && tag.closing) {
            for (var openIndex = openHtmlTags.length - 1; openIndex >= 0; openIndex -= 1) {
              if (openHtmlTags[openIndex].name === tag.name) {
                openHtmlTags.length = openIndex;
                break;
              }
            }
          } else if (tag.name && !tag.selfClosing && !voidHtmlTags[tag.name]) {
            openHtmlTags.push(tag);
          }
          index += tag.raw.length;
        } else {
          current += input.charAt(index);
          index += 1;
        }
      } else {
        current += input.charAt(index);
        index += 1;
      }
    }
    items.push((current + closeHtmlTags(openHtmlTags)).trim());
    return items.filter(function (item) { return item.length > 0; });
  }

  function shuffleItems(items) {
    for (var index = items.length - 1; index > 0; index -= 1) {
      var target = Math.floor(Math.random() * (index + 1));
      var current = items[index];
      items[index] = items[target];
      items[target] = current;
    }
    return items;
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
        var items = splitFieldValue(
          source,
          separator,
          itemMode === "html" &&
            container.getAttribute("data-preserve-html-wrappers") === "true"
        );
        var order = container.getAttribute("data-order");
        if (order === "random") {
          shuffleItems(items);
        } else if (order !== null && order !== "original") {
          warn("Unknown data-order; keeping original list order.");
        }

        var displayMode = container.getAttribute("data-display-mode");
        var legacyOverflow = container.getAttribute("data-overflow") || "all";
        var usesNewDisplayApi = displayMode !== null;
        if (displayMode === null) {
          displayMode = legacyOverflow === "hide" ? "limit" : legacyOverflow;
        }
        if (["all", "limit", "expand", "step"].indexOf(displayMode) === -1) {
          warn("Unknown list display mode; showing all list items.");
          displayMode = "all";
        }

        var displayLimitText = container.getAttribute("data-display-limit");
        var displayCountText = container.getAttribute("data-display-count");
        var legacyCountText = container.getAttribute("data-max-items");
        if (displayLimitText === null && displayMode === "limit") {
          displayLimitText = displayCountText === null ? legacyCountText : displayCountText;
        }
        var initialVisibleText = container.getAttribute("data-initial-visible");
        if (initialVisibleText === null && displayMode === "expand") {
          if (displayCountText !== null) initialVisibleText = displayCountText;
          else if (!usesNewDisplayApi) initialVisibleText = legacyCountText;
          else initialVisibleText = "1";
        }
        var displayLimit = displayLimitText === null ? null : Number(displayLimitText);
        var initialVisible = initialVisibleText === null ? null : Number(initialVisibleText);
        function isPositiveIntegerText(value) {
          return /^[1-9][0-9]*$/.test(value || "") && isFinite(Number(value));
        }
        if (displayMode === "limit" && !isPositiveIntegerText(displayLimitText)) {
          warn("A positive display limit is required for limit mode; showing all list items.");
          displayMode = "all";
        }
        if (displayMode === "expand" && !isPositiveIntegerText(initialVisibleText)) {
          warn("A positive initial visible count is required for expand mode; showing all list items.");
          displayMode = "all";
        }
        if (displayMode === "expand" && displayLimitText !== null &&
            (!isPositiveIntegerText(displayLimitText) || displayLimit < initialVisible)) {
          warn("The display limit must be at least initial_visible; showing all list items.");
          displayMode = "all";
        }

        var itemStyle = container.getAttribute("data-item-style") || "default";
        if (!/^[A-Za-z0-9_-]+$/.test(itemStyle)) {
          warn("Invalid data-item-style; using the default item style.");
          itemStyle = "default";
        }

        var list = document.createElement("ul");
        list.className = "anki-field-list__items";
        var itemCount = items.length;
        if (displayMode === "limit") itemCount = Math.min(displayLimit, items.length);
        if (displayMode === "expand" && displayLimit !== null) {
          itemCount = Math.min(displayLimit, items.length);
        }
        var visibleCount = displayMode === "expand"
          ? Math.min(initialVisible, itemCount)
          : itemCount;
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
        if (displayMode === "expand" && itemCount > visibleCount) {
          var button = document.createElement("button");
          button.type = "button";
          button.className = "anki-field-list__toggle";
          button.setAttribute("data-anki-list-toggle", "");
          button.setAttribute("aria-expanded", "false");
          button.setAttribute("aria-label", "Show " + (itemCount - visibleCount) + " more items");
          button.textContent = "Show " + (itemCount - visibleCount) + " more";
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
          previous.textContent = "‹";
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
          next.textContent = "›";
          navigation.appendChild(next);
          var component = container.parentNode;
          var titleRow = component && component.querySelector
            ? component.querySelector(".anki-component__heading") ||
              component.querySelector(".anki-component__title-row")
            : null;
          if (titleRow) titleRow.appendChild(navigation);
          else container.appendChild(navigation);
        }
        container.setAttribute("data-anki-list-processed", "true");
      }

      var toggle = container.querySelector("[data-anki-list-toggle]");
      var setExpanded = null;
      if (toggle) {
        var renderedList = container.querySelector(".anki-field-list__items");
        var hiddenAfterText = container.getAttribute("data-initial-visible");
        if (hiddenAfterText === null) hiddenAfterText = container.getAttribute("data-display-count");
        if (hiddenAfterText === null) hiddenAfterText = container.getAttribute("data-max-items");
        var hiddenAfter = Number(hiddenAfterText);
        setExpanded = function (expanded) {
          var wasExpanded = toggle.getAttribute("aria-expanded") === "true";
          if (wasExpanded === Boolean(expanded)) return false;
          Array.prototype.forEach.call(renderedList.children, function (item, index) {
            if (index >= hiddenAfter) item.hidden = !expanded;
          });
          toggle.setAttribute("aria-expanded", String(Boolean(expanded)));
          var hiddenCount = Math.max(0, renderedList.children.length - hiddenAfter);
          toggle.textContent = expanded ? "Show less" : "Show " + hiddenCount + " more";
          toggle.setAttribute(
            "aria-label",
            expanded ? "Show fewer list items" : "Show " + hiddenCount + " more items"
          );
          return true;
        };
        window.AnkiTemplate.bindOnce(
          toggle,
          "click",
          "anki-field-list-toggle",
          function () {
            setExpanded(toggle.getAttribute("aria-expanded") !== "true");
          }
        );
      }

      navigation = navigation || container.querySelector("[data-anki-list-step-navigation]");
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
          position.textContent = current < 0
            ? "0 / 0"
            : (current + 1) + " / " + stepItems.length;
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

      var actionScope = container.getAttribute("data-anki-action-scope");
      if (actionScope && typeof window.AnkiTemplate.registerAction === "function") {
        if (navigation) {
          var stepBy = function (direction) {
            var current = Number(container.getAttribute("data-step-index"));
            var target = Math.max(0, Math.min(stepItems.length - 1, current + direction));
            if (!stepItems.length || target === current) return false;
            updateStep(target);
            return true;
          };
          window.AnkiTemplate.registerAction(
            container,
            actionScope + ".next",
            function () { return stepBy(1); }
          );
          window.AnkiTemplate.registerAction(
            container,
            actionScope + ".previous",
            function () { return stepBy(-1); }
          );
        }
        if (toggle && setExpanded) {
          window.AnkiTemplate.registerAction(
            container,
            actionScope + ".next",
            function () { return setExpanded(true); }
          );
          window.AnkiTemplate.registerAction(
            container,
            actionScope + ".previous",
            function () { return setExpanded(false); }
          );
          window.AnkiTemplate.registerAction(
            container,
            actionScope + ".expand",
            function () {
              if (toggle.getAttribute("aria-expanded") !== "true") return setExpanded(true);
              return false;
            }
          );
        }
      }
    });
  }

  window.AnkiTemplate.splitFieldValue = splitFieldValue;
  window.AnkiTemplate.renderFieldLists = renderFieldLists;
  renderFieldLists(document);
})();
