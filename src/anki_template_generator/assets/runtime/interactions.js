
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
