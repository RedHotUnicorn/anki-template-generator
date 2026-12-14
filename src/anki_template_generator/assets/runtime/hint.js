(function () {
  var api = window.AnkiTemplate = window.AnkiTemplate || {};

  function splitHints(value, separator) {
    var input = String(value || "");
    if (!separator) return input.trim() ? [input.trim()] : [];
    var result = [];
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
        if (current.trim()) result.push(current.trim());
        current = "";
        index += separator.length;
      } else {
        current += input.charAt(index);
        index += 1;
      }
    }
    if (current.trim()) result.push(current.trim());
    return result;
  }

  function shuffleHints(items) {
    for (var index = items.length - 1; index > 0; index -= 1) {
      var target = Math.floor(Math.random() * (index + 1));
      var current = items[index];
      items[index] = items[target];
      items[target] = current;
    }
    return items;
  }

  function renderHints(root) {
    if (!root || typeof root.querySelectorAll !== "function") return;
    root.querySelectorAll("[data-anki-hint]").forEach(function (container) {
      if (container.getAttribute("data-anki-hint-processed") === "true") return;
      var source = container.querySelector("[data-anki-hint-source]");
      var button = container.querySelector("[data-anki-hint-next]");
      var value = container.querySelector("[data-anki-hint-value]");
      var level = container.querySelector("[data-anki-hint-level]");
      if (!source || !button || !value || !level) return;

      var hints = splitHints(
        source.textContent,
        container.getAttribute("data-separator") || "|"
      );
      if (container.getAttribute("data-order") === "random") {
        shuffleHints(hints);
      }

      if (!hints.length) {
        if (typeof container.remove === "function") container.remove();
        else if (container.parentNode) container.parentNode.removeChild(container);
        return;
      }

      var behavior = container.getAttribute("data-behavior") === "cycle"
        ? "cycle" : "stop";
      var placeholder = container.getAttribute("data-placeholder") || "?";
      var current = -1;
      container.setAttribute("data-anki-hint-processed", "true");

      function updateHintDisplay() {
        if (current < 0) {
          value.textContent = placeholder;
          level.textContent = "0 / " + hints.length;
          button.disabled = false;
          button.setAttribute("aria-label", "Reveal hint (0 of " + hints.length + ")");
          return;
        }
        value.textContent = hints[current];
        level.textContent = (current + 1) + " / " + hints.length;
        button.disabled = behavior === "stop" && current === hints.length - 1;
        button.setAttribute(
          "aria-label",
          button.disabled
            ? "Last hint (" + hints.length + " of " + hints.length + ")"
            : "Hint " + (current + 1) + " of " + hints.length + ". Reveal next hint"
        );
      }

      function revealNext() {
        if (current >= hints.length - 1) {
          if (behavior === "cycle") current = 0;
          else return false;
        } else {
          current += 1;
        }
        updateHintDisplay();
        return true;
      }

      function revealPrevious() {
        if (current <= 0) return false;
        current -= 1;
        updateHintDisplay();
        return true;
      }

      updateHintDisplay();
      if (typeof api.registerAction === "function") {
        api.registerAction(container, "hint.next", revealNext);
        api.registerAction(container, "hint.previous", revealPrevious);
      }

      if (typeof api.bindOnce === "function") {
        api.bindOnce(button, "click", "anki-hint-next", revealNext);
      } else {
        button.addEventListener("click", revealNext);
      }
    });
  }

  api.splitHints = splitHints;
  api.renderHints = renderHints;
  renderHints(document);
})();
