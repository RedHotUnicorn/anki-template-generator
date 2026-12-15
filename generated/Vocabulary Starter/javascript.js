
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

  var AUDIO_TARGET_SELECTORS = [
    ".gw-word-audio",
    "[data-anki-audio]",
    ".replay-button",
    "audio"
  ];

  function isAudioCandidate(element) {
    if (!element || typeof element.matches !== "function") return false;
    return AUDIO_TARGET_SELECTORS.some(function (selector) {
      return element.matches(selector);
    });
  }

  function collectAudioCandidates(scope) {
    var candidates = [];
    function visit(parent) {
      var children = parent && parent.children;
      if (!children) return;
      for (var index = 0; index < children.length; index += 1) {
        var child = children[index];
        if (isAudioCandidate(child)) candidates.push(child);
        visit(child);
      }
    }
    if (isAudioCandidate(scope)) candidates.push(scope);
    visit(scope);
    return candidates;
  }

  function isVisibleInCard(element, root) {
    var foundRoot = false;
    for (var node = element; node; node = node.parentNode) {
      if (node.hidden ||
          (typeof node.getAttribute === "function" &&
            (node.getAttribute("hidden") !== null ||
             node.getAttribute("aria-hidden") === "true"))) {
        return false;
      }
      if (typeof window.getComputedStyle === "function") {
        try {
          var style = window.getComputedStyle(node);
          if (style && (
              style.display === "none" ||
              style.visibility === "hidden" ||
              style.visibility === "collapse"
          )) return false;
        } catch (error) {
          // A detached or client-specific node may not have computed style.
        }
      }
      if (node === root) {
        foundRoot = true;
        break;
      }
    }
    if (!foundRoot) return false;

    if (typeof element.getBoundingClientRect !== "function") return true;
    var rect = element.getBoundingClientRect();
    if (!rect || typeof rect.top !== "number") return false;
    var bottom = typeof rect.bottom === "number"
      ? rect.bottom
      : rect.top + (typeof rect.height === "number" ? rect.height : 0);
    if (bottom <= rect.top) return false;
    var viewportHeight = window.innerHeight || 600;
    if (bottom <= 0 || rect.top >= viewportHeight) return false;

    var left = typeof rect.left === "number" ? rect.left : 0;
    var right = typeof rect.right === "number"
      ? rect.right
      : left + (typeof rect.width === "number" ? rect.width : 0);
    var viewportWidth = window.innerWidth || 0;
    if (viewportWidth && (right <= 0 || left >= viewportWidth)) return false;
    return true;
  }

  function resolveAudioPlaybackTarget(candidate) {
    if (typeof candidate.play === "function") return candidate;
    if (typeof candidate.querySelectorAll === "function") {
      var descendants = candidate.querySelectorAll("audio, .replay-button");
      for (var index = 0; index < descendants.length; index += 1) {
        var descendant = descendants[index];
        if (typeof descendant.play === "function" ||
            typeof descendant.click === "function") return descendant;
      }
    }
    return typeof candidate.click === "function" ? candidate : null;
  }

  function findFirstVisibleAudio(scope, root) {
    var candidates = collectAudioCandidates(scope);
    for (var index = 0; index < candidates.length; index += 1) {
      var candidate = candidates[index];
      if (!isVisibleInCard(candidate, root)) continue;
      var target = resolveAudioPlaybackTarget(candidate);
      if (target && isVisibleInCard(target, root)) return target;
    }
    return null;
  }

  function playAudioTarget(target) {
    try {
      if (typeof target.play === "function") {
        var playback = target.play();
        if (playback && typeof playback.catch === "function") {
          playback.catch(function () {});
        }
        return true;
      }
      if (typeof target.click === "function") {
        target.click();
        return true;
      }
    } catch (error) {
      return false;
    }
    return false;
  }

  function replayAudio() {
    var root = currentCardRoot();
    if (!root || typeof root.querySelectorAll !== "function") return false;

    var sections = Array.prototype.slice.call(root.querySelectorAll(".anki-component"));
    var activeSection = activeSectionElement();
    var activeIndex = sections.indexOf(activeSection);
    if (activeIndex < 0) {
      var firstAudio = findFirstVisibleAudio(root, root);
      return firstAudio ? playAudioTarget(firstAudio) : false;
    }

    var activeAudio = findFirstVisibleAudio(activeSection, root);
    if (activeAudio) return playAudioTarget(activeAudio);

    for (var index = activeIndex + 1; index < sections.length; index += 1) {
      var section = sections[index];
      if (!isVisibleInCard(section, root)) continue;
      var nextAudio = findFirstVisibleAudio(section, root);
      if (nextAudio) return playAudioTarget(nextAudio);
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

  function visibleElementRect(element) {
    var rect = elementRect(element);
    var viewportHeight = window.innerHeight || 600;
    if (!rect || rect.bottom <= 0 || rect.top >= viewportHeight) return null;
    return rect;
  }

  function nearestElementIndex(elements) {
    var viewportCenter = (window.innerHeight || 600) / 2;
    var bestIndex = -1;
    var bestDistance = Infinity;
    for (var index = 0; index < elements.length; index += 1) {
      var rect = visibleElementRect(elements[index]);
      if (!rect) continue;
      var distance = rect.top <= viewportCenter && rect.bottom >= viewportCenter
        ? 0
        : viewportCenter < rect.top
          ? rect.top - viewportCenter
          : viewportCenter - rect.bottom;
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
    var activeSection = activeSectionElement();
    var currentIndex = sections.indexOf(activeSection);
    var targetIndex = currentIndex < 0
      ? (direction > 0 ? 0 : -1)
      : currentIndex + direction;
    if (targetIndex < 0 || targetIndex >= sections.length) return false;

    var target = sections[targetIndex];
    if (typeof target.scrollIntoView !== "function") return false;
    selectedActiveRoot = root;
    selectedActiveSection = target;
    activeSectionSelectionInitialized = true;
    refreshActiveSectionIndicator(false);
    if (interactionDebugEnabled) refreshInteractionDebug(false);
    try {
      target.scrollIntoView({ behavior: "smooth", block: "center" });
    } catch (error) {
      target.scrollIntoView(true);
    }
    scheduleInteractionRefresh();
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

  function findActiveNavigationTarget(actionName) {
    var section = activeSectionElement();
    if (!section) return null;

    var controls = [];
    function addControlsFromSection(selector) {
      if (typeof section.matches === "function" && section.matches(selector)) {
        controls.push(section);
      }
      if (typeof section.querySelectorAll === "function") {
        Array.prototype.push.apply(controls, section.querySelectorAll(selector));
      }
    }
    addControlsFromSection("[data-anki-list]");
    addControlsFromSection("[data-anki-hint]");

    for (var index = 0; index < controls.length; index += 1) {
      var control = controls[index];
      var handlers = handlersByElement.get(control);
      var handler = null;
      var scope = null;
      var kind = "hint";
      if (control.getAttribute("data-anki-list") !== null) {
        scope = control.getAttribute("data-anki-action-scope");
        if (!scope) continue;
        kind = "list";
        handler = handlers && handlers[scope + "." + actionName];
      } else {
        handler = handlers && handlers["hint." + actionName];
      }
      if (typeof handler !== "function") continue;
      return {
        handler: handler,
        component: section,
        control: control,
        scope: scope,
        kind: kind
      };
    }
    return null;
  }

  function dispatchActiveListAction(actionName) {
    var target = findActiveNavigationTarget(actionName);
    if (!target) return false;
    return target.handler() !== false;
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
    return Array.from(new Set(available)).sort();
  };

  var interactionDebugEnabled = false;
  var interactionDebugPanel = null;
  var interactionDebugSummary = null;
  var interactionDebugContent = null;
  var interactionDebugStyle = null;
  var interactionDebugActiveSection = null;
  var activeSectionIndicator = null;
  var interactionDebugLastUserAction = null;
  var interactionEventsBound = false;
  var interactionRefreshPending = false;
  var interactionRefreshRecalculate = false;

  function debugComponentLabel(component) {
    if (!component) return "none";
    var title = typeof component.querySelector === "function"
      ? component.querySelector(".anki-component__title") : null;
    if (title && title.textContent) return title.textContent.replace(/^\s+|\s+$/g, "");
    var control = typeof component.querySelector === "function"
      ? component.querySelector("[data-anki-action-scope]") : null;
    var scope = control && control.getAttribute("data-anki-action-scope");
    if (scope) {
      return scope.replace(/[_-]+/g, " ").replace(/\b[a-z]/g, function (letter) {
        return letter.toUpperCase();
      });
    }
    var className = typeof component.className === "string" ? component.className : "";
    var classes = className.split(/\s+/);
    var labels = {
      "anki-component--term": "Term",
      "anki-component--hint": "Hint",
      "anki-component--mnemonic": "Mnemonics",
      "anki-component--definition-list": "Definitions",
      "anki-component--example-list": "Examples",
      "anki-component--rich-content": "Rich Content",
      "anki-component--regex-input": "Regex Input",
      "anki-component--cloze": "Cloze"
    };
    for (var index = 0; index < classes.length; index += 1) {
      if (labels[classes[index]]) return labels[classes[index]];
    }
    return "Component";
  }

  var selectedActiveSection = null;
  var selectedActiveRoot = null;
  var activeSectionSelectionInitialized = false;

  function activeSectionElement(recalculate) {
    var root = currentCardRoot();
    if (root !== selectedActiveRoot) {
      selectedActiveRoot = root;
      selectedActiveSection = null;
      activeSectionSelectionInitialized = false;
    }
    if (!activeSectionSelectionInitialized || recalculate) {
      var sections = root && typeof root.querySelectorAll === "function"
        ? Array.prototype.slice.call(root.querySelectorAll(".anki-component"))
        : [];
      var activeIndex = nearestElementIndex(sections);
      selectedActiveSection = activeIndex < 0 ? null : sections[activeIndex];
      activeSectionSelectionInitialized = true;
    }
    return selectedActiveSection;
  }

  function refreshActiveSectionIndicator(recalculate) {
    var activeSection = activeSectionElement(Boolean(recalculate));
    if (activeSectionIndicator && activeSectionIndicator !== activeSection) {
      removeDebugAttribute(activeSectionIndicator, "data-atg-active-section");
    }
    activeSectionIndicator = activeSection;
    if (activeSectionIndicator &&
        typeof activeSectionIndicator.setAttribute === "function") {
      activeSectionIndicator.setAttribute("data-atg-active-section", "true");
    }
    return activeSection;
  }

  function removeDebugAttribute(element, attribute) {
    if (!element) return;
    if (typeof element.removeAttribute === "function") {
      element.removeAttribute(attribute);
    } else if (typeof element.setAttribute === "function") {
      element.setAttribute(attribute, "false");
    }
  }

  function ensureInteractionDebugUi() {
    var root = currentCardRoot();
    if (!root || typeof root.appendChild !== "function" ||
        typeof document.createElement !== "function") return false;

    if (interactionDebugPanel && interactionDebugPanel.parentNode !== root) {
      if (interactionDebugPanel.parentNode &&
          typeof interactionDebugPanel.parentNode.removeChild === "function") {
        interactionDebugPanel.parentNode.removeChild(interactionDebugPanel);
      }
      interactionDebugPanel = null;
      interactionDebugSummary = null;
      interactionDebugContent = null;
    }
    if (interactionDebugStyle && interactionDebugStyle.parentNode !== root) {
      if (interactionDebugStyle.parentNode &&
          typeof interactionDebugStyle.parentNode.removeChild === "function") {
        interactionDebugStyle.parentNode.removeChild(interactionDebugStyle);
      }
      interactionDebugStyle = null;
    }
    if (!interactionDebugStyle) {
      interactionDebugStyle = document.createElement("style");
      interactionDebugStyle.setAttribute("data-atg-debug-style", "true");
      interactionDebugStyle.textContent =
        '[data-atg-debug-active="true"]{outline:3px solid #ff5252!important;outline-offset:3px!important;}' +
        '[data-atg-debug-panel="true"]{display:block!important;position:static!important;' +
        'z-index:auto!important;width:100%!important;max-height:none!important;margin:0 0 .7rem!important;' +
        'overflow:visible!important;box-sizing:border-box!important;padding:0!important;' +
        'border:1px solid rgba(88,123,112,.38)!important;border-radius:7px!important;' +
        'background:rgba(16,20,24,.045)!important;color:inherit!important;' +
        'font:10px/1.35 ui-monospace,Menlo,monospace!important;white-space:normal!important;' +
        'overflow-wrap:anywhere!important;pointer-events:auto!important;}' +
        '[data-atg-debug-panel="true"]>summary{cursor:pointer!important;padding:6px 8px!important;' +
        'font:600 10px/1.35 ui-monospace,Menlo,monospace!important;}' +
        '[data-atg-debug-content="true"]{margin:0!important;padding:6px 8px 8px!important;' +
        'border-top:1px solid rgba(88,123,112,.22)!important;' +
        'font:10px/1.4 ui-monospace,Menlo,monospace!important;' +
        'white-space:pre-wrap!important;overflow-wrap:anywhere!important;}';
      root.appendChild(interactionDebugStyle);
    }
    if (!interactionDebugPanel) {
      interactionDebugPanel = document.createElement("details");
      interactionDebugPanel.setAttribute("data-atg-debug-panel", "true");
      interactionDebugSummary = document.createElement("summary");
      interactionDebugSummary.setAttribute("data-atg-debug-summary", "true");
      interactionDebugContent = document.createElement("pre");
      interactionDebugContent.setAttribute("data-atg-debug-content", "true");
      interactionDebugPanel.appendChild(interactionDebugSummary);
      interactionDebugPanel.appendChild(interactionDebugContent);
      interactionDebugPanel.open = false;
    }
    if (interactionDebugPanel.parentNode !== root || root.firstChild !== interactionDebugPanel) {
      if (typeof root.insertBefore === "function") {
        root.insertBefore(interactionDebugPanel, root.firstChild || null);
      } else if (interactionDebugPanel.parentNode !== root) {
        root.appendChild(interactionDebugPanel);
      }
    }
    return true;
  }

  function refreshInteractionDebug(recalculateSection) {
    if (!interactionDebugEnabled || !ensureInteractionDebugUi()) return;
    var root = currentCardRoot();
    var side = root && typeof root.className === "string" &&
      root.className.indexOf("anki-component-card--back") !== -1 ? "BACK" : "FRONT";
    var activeSection = refreshActiveSectionIndicator(recalculateSection);
    if (interactionDebugActiveSection && interactionDebugActiveSection !== activeSection) {
      removeDebugAttribute(interactionDebugActiveSection, "data-atg-debug-active");
    }
    interactionDebugActiveSection = activeSection;
    if (activeSection && typeof activeSection.setAttribute === "function") {
      activeSection.setAttribute("data-atg-debug-active", "true");
    }

    var config = api._interactionConfig || {};
    var userActions = config.user_actions || {};
    var slots = Object.keys(userActions).sort(function (left, right) {
      return Number(left) - Number(right);
    });
    var lines = [
      "User Action bridges:"
    ];
    if (!slots.length) lines.push("  (none configured)");
    slots.forEach(function (slot) {
      var name = "userJs" + slot;
      var ready = typeof window[name] === "function" &&
        window[name] === userActionBridges[slot];
      var conflict = (api._userActionConflicts || []).some(function (message) {
        return message.indexOf(name) === 0;
      });
      lines.push(
        "  " + slot + ": " + userActions[slot] + " [" +
        (ready ? "BRIDGE READY" : conflict ? "CONFLICT" : "NOT INSTALLED") + "]"
      );
    });
    lines.push(
      "Last User Action: " +
      (interactionDebugLastUserAction || "no callback received yet")
    );
    lines.push(
      "Active section: " +
      (activeSection ? debugComponentLabel(activeSection) : "none visible")
    );
    var activeList = findActiveNavigationTarget("next");
    lines.push(
      "Active list target: " +
      (activeList
        ? debugComponentLabel(activeList.component) +
          (activeList.scope ? " (scope: " + activeList.scope + ")" : " (Hint)")
        : "none")
    );

    var activeLabel = activeSection ? debugComponentLabel(activeSection) : "none";
    var targetLabel = activeList ? debugComponentLabel(activeList.component) : "none";
    interactionDebugSummary.textContent =
      "ATG DEBUG | " + side + " | Active: " + activeLabel + " | List: " + targetLabel;
    interactionDebugContent.textContent = lines.join("\n");
  }

  function scheduleInteractionRefresh(event) {
    if (event) interactionRefreshRecalculate = true;
    if (interactionRefreshPending) return;
    interactionRefreshPending = true;
    var callback = function () {
      interactionRefreshPending = false;
      var recalculate = interactionRefreshRecalculate;
      interactionRefreshRecalculate = false;
      if (interactionDebugEnabled) refreshInteractionDebug(recalculate);
      else refreshActiveSectionIndicator(recalculate);
    };
    if (typeof window.requestAnimationFrame === "function") {
      window.requestAnimationFrame(callback);
    } else if (typeof window.setTimeout === "function") {
      window.setTimeout(callback, 16);
    } else {
      callback();
    }
  }

  function bindInteractionEvents() {
    if (interactionEventsBound) return;
    interactionEventsBound = true;
    if (typeof window.addEventListener === "function") {
      window.addEventListener("scroll", scheduleInteractionRefresh, { passive: true });
      window.addEventListener("resize", scheduleInteractionRefresh);
    }
    if (typeof document.addEventListener === "function") {
      document.addEventListener("scroll", scheduleInteractionRefresh, true);
    }
  }

  function setInteractionDebugEnabled(enabled) {
    interactionDebugEnabled = Boolean(enabled);
    bindInteractionEvents();
    if (interactionDebugEnabled) {
      refreshInteractionDebug();
      return;
    }
    if (interactionDebugActiveSection) {
      removeDebugAttribute(interactionDebugActiveSection, "data-atg-debug-active");
      interactionDebugActiveSection = null;
    }
    [interactionDebugPanel, interactionDebugStyle].forEach(function (element) {
      if (element && element.parentNode &&
          typeof element.parentNode.removeChild === "function") {
        element.parentNode.removeChild(element);
      }
    });
    interactionDebugPanel = null;
    interactionDebugSummary = null;
    interactionDebugContent = null;
    interactionDebugStyle = null;
    interactionDebugLastUserAction = null;
    refreshActiveSectionIndicator();
  }

  api.refreshInteractionDebug = refreshInteractionDebug;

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
      var bridge = function () {
        var result;
        try {
          result = dispatchAction(actionName);
        } catch (error) {
          if (interactionDebugEnabled) {
            interactionDebugLastUserAction =
              "slot " + slot + " (" + name + ") -> " + actionName + " : THREW " +
              (error && error.message ? error.message : "unknown error");
            refreshInteractionDebug();
          }
          throw error;
        }
        if (interactionDebugEnabled) {
          interactionDebugLastUserAction =
            "slot " + slot + " (" + name + ") -> " + actionName +
            " : " + (result ? "SUCCESS" : "returned false (no target or boundary)");
          refreshInteractionDebug();
        }
        return result;
      };
      userActionBridges[slot] = bridge;
      window[name] = bridge;
    });

    bindInteractionEvents();
    setInteractionDebugEnabled(api._interactionConfig.debug === true);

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
(function () {
window.customActions = window.customActions || {};
window.customActions.replayWord = function () {
  var audio = document.querySelector(".gw-word-audio");
  if (audio && typeof audio.play === "function") {
    audio.play();
    return;
  }

  var replayButton = document.querySelector(".replay-button");
  if (replayButton && typeof replayButton.click === "function") {
    replayButton.click();
  }
};

}).call(window);
window.AnkiTemplate.configureInteractions({"keyboard":[{"key":"ArrowLeft","action":"list.active.previous","ctrl":false,"alt":false,"shift":false,"prevent_default":true},{"key":"ArrowRight","action":"list.active.next","ctrl":false,"alt":false,"shift":false,"prevent_default":true},{"key":"ArrowUp","action":"card.section_previous","ctrl":false,"alt":false,"shift":true,"prevent_default":true},{"key":"ArrowDown","action":"card.section_next","ctrl":false,"alt":false,"shift":true,"prevent_default":true},{"key":"r","action":"audio.replay","ctrl":false,"alt":false,"shift":false,"prevent_default":true},{"key":"p","action":"custom.replayWord","ctrl":false,"alt":false,"shift":false,"prevent_default":false}],"user_actions":{"1":"audio.replay","2":"card.section_previous","3":"card.section_next","4":"list.active.previous","5":"list.active.next"},"debug":true});
