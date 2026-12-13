
(function () {
  var api = window.AnkiTemplate = window.AnkiTemplate || {};
  var handlersByElement = api._interactionHandlersByElement;
  if (!handlersByElement) {
    handlersByElement = new WeakMap();
    api._interactionHandlersByElement = handlersByElement;
  }
  var userActionBridges = api._userActionBridges;
  if (!userActionBridges) {
    userActionBridges = Object.create(null);
    api._userActionBridges = userActionBridges;
  }
  var globalActions = api._globalActions;
  if (!globalActions) {
    globalActions = Object.create(null);
    api._globalActions = globalActions;
  }

  api.registerAction = function (element, actionName, handler) {
    if (!element || typeof actionName !== "string" || typeof handler !== "function") return;
    var handlers = handlersByElement.get(element);
    if (!handlers) {
      handlers = Object.create(null);
      handlersByElement.set(element, handlers);
    }
    handlers[actionName] = handler;
  };

  function currentCardRoot() {
    return document.querySelector(".anki-component-card--back") ||
      document.querySelector(".anki-component-card--front") || document;
  }

  function replayAudio() {
    var root = currentCardRoot();
    var target = root.querySelector(".gw-word-audio") ||
      root.querySelector("[data-anki-audio]") ||
      root.querySelector(".replay-button") ||
      document.querySelector(".gw-word-audio") ||
      document.querySelector("[data-anki-audio]") ||
      document.querySelector(".replay-button");
    if (!target) return false;
    if (typeof target.play === "function") {
      target.play();
      return true;
    }
    var replayButton = typeof target.querySelector === "function"
      ? target.querySelector(".replay-button") : null;
    if (replayButton && typeof replayButton.click === "function") {
      replayButton.click();
      return true;
    }
    if (typeof target.click === "function") {
      target.click();
      return true;
    }
    return false;
  }

  function scrollCard(direction) {
    if (typeof window.scrollBy !== "function") return false;
    var amount = Math.max(160, Math.round((window.innerHeight || 600) * 0.7));
    try {
      window.scrollBy({ top: direction * amount, behavior: "smooth" });
    } catch (error) {
      window.scrollBy(0, direction * amount);
    }
    return true;
  }

  function elementRect(element) {
    if (!element || element.hidden ||
        typeof element.getBoundingClientRect !== "function") return null;
    var rect = element.getBoundingClientRect();
    if (!rect || typeof rect.top !== "number") return null;
    var bottom = typeof rect.bottom === "number"
      ? rect.bottom
      : rect.top + (typeof rect.height === "number" ? rect.height : 0);
    if (bottom <= rect.top) return null;
    return {
      top: rect.top,
      bottom: bottom,
      center: (rect.top + bottom) / 2
    };
  }

  function nearestElementIndex(elements) {
    var viewportCenter = (window.innerHeight || 600) / 2;
    var bestIndex = -1;
    var bestDistance = Infinity;
    for (var index = 0; index < elements.length; index += 1) {
      var rect = elementRect(elements[index]);
      if (!rect) continue;
      var distance = Math.abs(rect.center - viewportCenter);
      if (distance < bestDistance) {
        bestDistance = distance;
        bestIndex = index;
      }
    }
    return bestIndex;
  }

  function scrollToAdjacentSection(direction) {
    var root = currentCardRoot();
    if (!root || typeof root.querySelectorAll !== "function") return false;
    var sections = Array.prototype.filter.call(
      root.querySelectorAll(".anki-component"),
      function (element) { return Boolean(elementRect(element)); }
    );
    var currentIndex = nearestElementIndex(sections);
    var targetIndex = currentIndex < 0
      ? (direction > 0 ? 0 : -1)
      : currentIndex + direction;
    if (targetIndex < 0 || targetIndex >= sections.length) return false;

    var target = sections[targetIndex];
    if (typeof target.scrollIntoView !== "function") return false;
    try {
      target.scrollIntoView({ behavior: "smooth", block: "center" });
    } catch (error) {
      target.scrollIntoView(true);
    }
    return true;
  }

  function componentForList(list) {
    if (typeof list.closest === "function") {
      var component = list.closest(".anki-component");
      if (component) return component;
    }
    for (var parent = list.parentNode; parent; parent = parent.parentNode) {
      var className = typeof parent.className === "string" ? parent.className : "";
      if ((" " + className + " ").indexOf(" anki-component ") !== -1) return parent;
    }
    return list;
  }

  function dispatchActiveListAction(actionName) {
    var root = currentCardRoot();
    if (!root || typeof root.querySelectorAll !== "function") return false;
    var candidates = [];
    var components = [];
    var controls = Array.prototype.slice.call(
      root.querySelectorAll("[data-anki-list]")
    );
    Array.prototype.push.apply(
      controls,
      root.querySelectorAll("[data-anki-hint]")
    );
    controls.forEach(function (control) {
      var handlers = handlersByElement.get(control);
      var handler = null;
      if (control.getAttribute("data-anki-list") !== null) {
        if (control.getAttribute("data-display-mode") !== "step") return;
        var scope = control.getAttribute("data-anki-action-scope");
        if (!scope) return;
        handler = handlers && handlers[scope + "." + actionName];
      } else {
        handler = handlers && handlers["hint." + actionName];
      }
      if (typeof handler !== "function") return;

      var component = componentForList(control);
      if (!elementRect(component)) return;
      candidates.push(handler);
      components.push(component);
    });

    var activeIndex = nearestElementIndex(components);
    if (activeIndex < 0) return false;
    return candidates[activeIndex]() !== false;
  }

  globalActions["audio.replay"] = replayAudio;
  globalActions["card.scroll_up"] = function () { return scrollCard(-1); };
  globalActions["card.scroll_down"] = function () { return scrollCard(1); };
  globalActions["card.section_next"] = function () { return scrollToAdjacentSection(1); };
  globalActions["card.section_previous"] = function () { return scrollToAdjacentSection(-1); };
  globalActions["list.active.next"] = function () {
    return dispatchActiveListAction("next");
  };
  globalActions["list.active.previous"] = function () {
    return dispatchActiveListAction("previous");
  };

  function actionTargets(scope) {
    return Array.prototype.filter.call(
      document.querySelectorAll("[data-anki-action-scope]"),
      function (element) {
        return element.getAttribute("data-anki-action-scope") === scope &&
          handlersByElement.has(element);
      }
    );
  }

  function dispatchAction(actionName) {
    if (typeof actionName !== "string") return false;
    var globalHandler = globalActions[actionName];
    if (globalHandler) return globalHandler() !== false;

    if (actionName.indexOf("custom.") === 0) {
      var customName = actionName.slice("custom.".length);
      var customActions = window.customActions;
      if (!customActions || !Object.prototype.hasOwnProperty.call(customActions, customName) ||
          typeof customActions[customName] !== "function") return false;
      customActions[customName].call(customActions);
      return true;
    }

    var separator = actionName.lastIndexOf(".");
    if (separator <= 0) return false;
    var scope = actionName.slice(0, separator);
    var targets = actionTargets(scope);
    var backRoot = document.querySelector(".anki-component-card--back");
    if (backRoot && targets.length && typeof targets[0].closest === "function") {
      var backTargets = targets.filter(function (element) {
        return element.closest(".anki-component-card--back") === backRoot;
      });
      if (backTargets.length) targets = backTargets;
    }
    for (var index = targets.length - 1; index >= 0; index -= 1) {
      var handlers = handlersByElement.get(targets[index]);
      var handler = handlers && handlers[actionName];
      if (handler) return handler() !== false;
    }
    return false;
  }

  api.dispatchAction = dispatchAction;
  api.getAvailableActions = function () {
    var available = Object.keys(globalActions);
    document.querySelectorAll("[data-anki-action-scope]").forEach(function (element) {
      var handlers = handlersByElement.get(element);
      if (handlers) available = available.concat(Object.keys(handlers));
    });
    document.querySelectorAll("[data-anki-hint]").forEach(function (element) {
      var handlers = handlersByElement.get(element);
      if (handlers) available = available.concat(Object.keys(handlers));
    });
    return Array.from(new Set(available)).sort();
  };

  function isEditableTarget(target) {
    if (!target) return false;
    if (target.isContentEditable) return true;
    return typeof target.closest === "function" && Boolean(
      target.closest('input, textarea, select, [contenteditable]:not([contenteditable="false"])')
    );
  }

  function keysMatch(binding, event) {
    var pressedKey = event.key || "";
    var configuredKey = binding.key;
    if (pressedKey.length === 1 && configuredKey.length === 1) {
      pressedKey = pressedKey.toLowerCase();
      configuredKey = configuredKey.toLowerCase();
    }
    return pressedKey === configuredKey &&
      Boolean(event.ctrlKey) === binding.ctrl &&
      Boolean(event.altKey) === binding.alt &&
      Boolean(event.shiftKey) === binding.shift;
  }

  api.configureInteractions = function (config) {
    api._interactionConfig = config || { keyboard: [], user_actions: {} };
    var userActions = api._interactionConfig.user_actions || {};
    api._userActionConflicts = [];

    Object.keys(userActionBridges).forEach(function (slot) {
      var name = "userJs" + slot;
      if (window[name] === userActionBridges[slot] && !userActions[slot]) {
        delete window[name];
        delete userActionBridges[slot];
      }
    });
    Object.keys(userActions).forEach(function (slot) {
      var name = "userJs" + slot;
      var current = window[name];
      if (current !== undefined && current !== userActionBridges[slot]) {
        var conflict = name + " is already defined; keeping the existing function/value";
        api._userActionConflicts.push(conflict);
        if (window.console && typeof window.console.warn === "function") {
          window.console.warn(conflict);
        }
        return;
      }
      var actionName = userActions[slot];
      var bridge = function () { return dispatchAction(actionName); };
      userActionBridges[slot] = bridge;
      window[name] = bridge;
    });

    var keyboard = api._interactionConfig.keyboard || [];
    if (keyboard.length && typeof api.bindOnce === "function") {
      api.bindOnce(document, "keydown", "anki-interaction-keyboard", function (event) {
        if (isEditableTarget(event.target)) return;
        var bindings = (api._interactionConfig && api._interactionConfig.keyboard) || [];
        bindings.forEach(function (binding) {
          if (!keysMatch(binding, event)) return;
          var invoked = dispatchAction(binding.action);
          if (invoked && binding.prevent_default && event.cancelable !== false) {
            event.preventDefault();
          }
        });
      });
    }
  };
})();
