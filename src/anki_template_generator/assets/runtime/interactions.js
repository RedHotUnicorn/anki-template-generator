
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

  // V3 components keep their wrapper class. V4 feature roots are standalone
  // sections and must participate in the same active-section navigation.
  var COMPONENT_SELECTOR = [
    ".anki-component",
    "[data-atg-v4-content]",
    "[data-atg-v4-relation]",
    "[data-atg-v4-relation-result]",
    "[data-atg-v4-reorder]",
    "[data-atg-v4-reorder-result]",
    "[data-atg-v4-answer]",
    "[data-atg-v4-answer-result]",
    "[data-atg-v4-reveal]",
    "[data-atg-v4-random-cloze]"
  ].join(", ");

  function registerGlobalAction(actionName, handler) {
    if (typeof actionName !== "string" || !actionName ||
        actionName.trim() !== actionName || typeof handler !== "function") {
      return false;
    }
    if (Object.prototype.hasOwnProperty.call(globalActions, actionName)) {
      if (globalActions[actionName] === handler) return true;
      if (typeof api.reportDiagnostic === "function") {
        api.reportDiagnostic(
          "WARNING",
          "GLOBAL_ACTION_ALREADY_REGISTERED",
          "Global action '" + actionName + "' is already registered; the existing handler was kept."
        );
      }
      return false;
    }
    globalActions[actionName] = handler;
    return true;
  }

  api.registerGlobalAction = registerGlobalAction;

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

    var sections = renderedComponents(root);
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

  function isRenderedComponent(element, root) {
    if (!element || !root) return false;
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
      if (node === root) return Boolean(elementRect(element));
    }
    return false;
  }

  function renderedComponents(root) {
    if (!root || typeof root.querySelectorAll !== "function") return [];
    return Array.prototype.filter.call(
      root.querySelectorAll(COMPONENT_SELECTOR),
      function (element) { return isRenderedComponent(element, root); }
    );
  }

  function nearestElementIndex(elements, root) {
    var viewportHeight = window.innerHeight || 600;
    var rootRect = elementRect(root);

    // At the bottom of a long card the last section cannot always be centered.
    // Prefer the final visible component once the card's bottom has entered the
    // viewport; otherwise the previous section can remain closest to center.
    if (rootRect && rootRect.top < 0 && rootRect.bottom <= viewportHeight + 1) {
      for (var lastIndex = elements.length - 1; lastIndex >= 0; lastIndex -= 1) {
        if (visibleElementRect(elements[lastIndex])) return lastIndex;
      }
    }

    var viewportCenter = viewportHeight / 2;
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
    var sections = renderedComponents(root);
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
    if (interactionDebugOpen) refreshInteractionDebug(false);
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

  registerGlobalAction("audio.replay", replayAudio);
  registerGlobalAction("diagnostics.toggle", function () { return api.toggleDiagnostics(); });
  registerGlobalAction("card.scroll_up", function () { return scrollCard(-1); });
  registerGlobalAction("card.scroll_down", function () { return scrollCard(1); });
  registerGlobalAction("card.section_next", function () { return scrollToAdjacentSection(1); });
  registerGlobalAction("card.section_previous", function () { return scrollToAdjacentSection(-1); });
  registerGlobalAction("list.active.next", function () {
    return dispatchActiveListAction("next");
  });
  registerGlobalAction("list.active.previous", function () {
    return dispatchActiveListAction("previous");
  });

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
    if (typeof globalHandler === "function") return globalHandler() !== false;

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

  var diagnosticsUi = api._diagnosticsUi || {};
  var interactionDebugOpen = Boolean(api._diagnosticsOpen);
  var interactionDebugPanel = diagnosticsUi.panel || null;
  var interactionDebugSummary = diagnosticsUi.summary || null;
  var interactionDebugContent = diagnosticsUi.content || null;
  var interactionDebugStyle = diagnosticsUi.style || null;
  var interactionDebugActiveSection = null;
  var activeSectionIndicator = null;
  var diagnosticEvents = api._diagnosticEvents || [];
  var diagnosticEventLimit = 50;
  var currentRootAtInitialization = currentCardRoot();
  if (currentRootAtInitialization && currentRootAtInitialization.className &&
      String(currentRootAtInitialization.className).indexOf("anki-component-card--front") !== -1) {
    diagnosticEvents.length = 0;
    api._diagnosticsLastUserAction = null;
    api._diagnosticsOpen = false;
    interactionDebugOpen = false;
  }
  var interactionDebugLastUserAction = api._diagnosticsLastUserAction || null;
  api._diagnosticEvents = diagnosticEvents;
  var interactionEventsBound = Boolean(api._interactionEventsBound);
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
    if (scope) return scope.replace(/[_-]+/g, " ").replace(/\b[a-z]/g, function (letter) {
      return letter.toUpperCase();
    });
    var classes = (typeof component.className === "string" ? component.className : "").split(/\s+/);
    var labels = {
      "anki-component--term": "Term", "anki-component--hint": "Hint",
      "anki-component--mnemonic": "Mnemonics", "anki-component--definition-list": "Definitions",
      "anki-component--example-list": "Examples", "anki-component--rich-content": "Rich Content",
      "anki-component--regex-input": "Regex Input", "anki-component--cloze": "Cloze"
    };
    for (var index = 0; index < classes.length; index += 1) {
      if (labels[classes[index]]) return labels[classes[index]];
    }
    return "Component";
  }

  function diagnosticText(value, maxLength) {
    var text = value === undefined || value === null ? "" : String(value);
    return text.length > maxLength ? text.slice(0, maxLength - 1) + "…" : text;
  }

  function diagnosticContextText(context) {
    if (context === undefined || context === null) return "";
    if (typeof context !== "object") return diagnosticText(context, 180);
    var parts = [];
    Object.keys(context).slice(0, 8).forEach(function (key) {
      var value = context[key];
      if (value === undefined || value === null ||
          (typeof value !== "string" && typeof value !== "number" &&
           typeof value !== "boolean")) return;
      parts.push(key + "=" + diagnosticText(value, 80));
    });
    return parts.join(", ");
  }

  api.reportDiagnostic = function (level, code, message, context) {
    var normalizedLevel = String(level || "INFO").toUpperCase();
    if (["INFO", "WARNING", "ERROR"].indexOf(normalizedLevel) === -1) {
      normalizedLevel = "WARNING";
    }
    var event = {
      level: normalizedLevel,
      code: diagnosticText(code || "GENERAL", 60),
      message: diagnosticText(message || "", 240),
      context: diagnosticContextText(context),
      time: Date.now()
    };
    diagnosticEvents.push(event);
    if (diagnosticEvents.length > diagnosticEventLimit) {
      diagnosticEvents.splice(0, diagnosticEvents.length - diagnosticEventLimit);
    }
    if (interactionDebugOpen) refreshInteractionDebug();
    return event;
  };

  api.getDiagnostics = function () {
    return diagnosticEvents.map(function (event) {
      return {
        level: event.level, code: event.code, message: event.message,
        context: event.context, time: event.time
      };
    });
  };

  api.clearDiagnostics = function () {
    diagnosticEvents.length = 0;
    if (interactionDebugOpen) refreshInteractionDebug();
  };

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
      var sections = renderedComponents(root);
      var activeIndex = nearestElementIndex(sections, root);
      selectedActiveSection = activeIndex < 0 ? null : sections[activeIndex];
      activeSectionSelectionInitialized = true;
    }
    return selectedActiveSection;
  }

  function refreshActiveSectionIndicator(recalculate) {
    var activeSection = activeSectionElement(Boolean(recalculate));
    // Keep a single section usable for navigation, but do not decorate it as active.
    var nextIndicator = renderedComponents(currentCardRoot()).length > 1
      ? activeSection
      : null;
    if (activeSectionIndicator && activeSectionIndicator !== nextIndicator) {
      removeDebugAttribute(activeSectionIndicator, "data-atg-active-section");
    }
    activeSectionIndicator = nextIndicator;
    if (activeSectionIndicator &&
        typeof activeSectionIndicator.setAttribute === "function") {
      activeSectionIndicator.setAttribute("data-atg-active-section", "true");
    }
    return activeSection;
  }

  function removeDebugAttribute(element, attribute) {
    if (!element) return;
    if (typeof element.removeAttribute === "function") element.removeAttribute(attribute);
    else if (typeof element.setAttribute === "function") element.setAttribute(attribute, "false");
  }

  function ensureInteractionDebugUi() {
    var root = currentCardRoot();
    if (!root || typeof root.appendChild !== "function" ||
        typeof document.createElement !== "function") return false;
    if (interactionDebugPanel && interactionDebugPanel.parentNode !== root) {
      if (interactionDebugPanel.parentNode && interactionDebugPanel.parentNode.removeChild) {
        interactionDebugPanel.parentNode.removeChild(interactionDebugPanel);
      }
      interactionDebugPanel = interactionDebugSummary = interactionDebugContent = null;
    }
    if (interactionDebugStyle && interactionDebugStyle.parentNode !== root) {
      if (interactionDebugStyle.parentNode && interactionDebugStyle.parentNode.removeChild) {
        interactionDebugStyle.parentNode.removeChild(interactionDebugStyle);
      }
      interactionDebugStyle = null;
    }
    if (!interactionDebugStyle) {
      interactionDebugStyle = document.createElement("style");
      interactionDebugStyle.setAttribute("data-atg-debug-style", "true");
      interactionDebugStyle.textContent =
        '[data-atg-debug-active="true"]{outline:3px solid #ff5252!important;outline-offset:3px!important;}' +
        '[data-atg-debug-panel="true"]{position:fixed!important;top:max(8px,env(safe-area-inset-top))!important;' +
        'left:max(8px,env(safe-area-inset-left))!important;right:max(8px,env(safe-area-inset-right))!important;' +
        'z-index:2147483647!important;width:auto!important;max-width:720px!important;max-height:85vh!important;' +
        'margin:0 auto!important;display:flex!important;flex-direction:column!important;box-sizing:border-box!important;' +
        'padding:10px!important;border:1px solid rgba(88,123,112,.65)!important;border-radius:10px!important;' +
        'background:#f7f9f8!important;color:#18211e!important;box-shadow:0 8px 32px rgba(0,0,0,.32)!important;' +
        'font:12px/1.4 ui-monospace,Menlo,monospace!important;overflow:hidden!important;pointer-events:auto!important;}' +
        '[data-atg-debug-panel="true"][hidden]{display:none!important;}' +
        '[data-atg-debug-header="true"]{display:flex!important;align-items:center!important;' +
        'justify-content:space-between!important;gap:12px!important;margin:0 0 8px!important;}' +
        '[data-atg-debug-close="true"]{appearance:none!important;border:0!important;border-radius:6px!important;' +
        'padding:5px 9px!important;background:#e4eae7!important;color:#18211e!important;font:inherit!important;}' +
        '[data-atg-debug-content="true"]{display:block!important;max-height:72vh!important;margin:0!important;' +
        'padding:8px!important;overflow:auto!important;border-radius:6px!important;background:#edf1ef!important;' +
        'font:11px/1.45 ui-monospace,Menlo,monospace!important;white-space:pre-wrap!important;overflow-wrap:anywhere!important;}';
      root.appendChild(interactionDebugStyle);
    }
    if (!interactionDebugPanel) {
      interactionDebugPanel = document.createElement("section");
      interactionDebugPanel.setAttribute("data-atg-debug-panel", "true");
      interactionDebugPanel.setAttribute("role", "dialog");
      interactionDebugPanel.setAttribute("aria-label", "ATG diagnostics");
      interactionDebugPanel.hidden = true;
      var header = document.createElement("header");
      header.setAttribute("data-atg-debug-header", "true");
      interactionDebugSummary = document.createElement("strong");
      interactionDebugSummary.setAttribute("data-atg-debug-summary", "true");
      interactionDebugSummary.textContent = "ATG DIAGNOSTICS";
      var close = document.createElement("button");
      close.type = "button";
      close.setAttribute("data-atg-debug-close", "true");
      close.setAttribute("aria-label", "Close diagnostics");
      close.textContent = "Close";
      header.appendChild(interactionDebugSummary);
      header.appendChild(close);
      interactionDebugContent = document.createElement("pre");
      interactionDebugContent.setAttribute("data-atg-debug-content", "true");
      interactionDebugPanel.appendChild(header);
      interactionDebugPanel.appendChild(interactionDebugContent);
      if (close.addEventListener) close.addEventListener("click", function () {
        setInteractionDebugOpen(false);
      });
    }
    if (interactionDebugPanel.parentNode !== root) root.appendChild(interactionDebugPanel);
    api._diagnosticsUi = {
      panel: interactionDebugPanel,
      summary: interactionDebugSummary,
      content: interactionDebugContent,
      style: interactionDebugStyle
    };
    return true;
  }

  function refreshInteractionDebug(recalculateSection) {
    if (!ensureInteractionDebugUi()) return;
    var root = currentCardRoot();
    var side = root && typeof root.className === "string" &&
      root.className.indexOf("anki-component-card--back") !== -1 ? "BACK" : "FRONT";
    var activeSection = refreshActiveSectionIndicator(recalculateSection);
    if (interactionDebugActiveSection && interactionDebugActiveSection !== activeSection) {
      removeDebugAttribute(interactionDebugActiveSection, "data-atg-debug-active");
    }
    interactionDebugActiveSection = activeSection;
    if (interactionDebugOpen && activeSection && activeSection.setAttribute) {
      activeSection.setAttribute("data-atg-debug-active", "true");
    } else if (!interactionDebugOpen && interactionDebugActiveSection) {
      removeDebugAttribute(interactionDebugActiveSection, "data-atg-debug-active");
    }

    var config = api._interactionConfig || {};
    var userActions = config.user_actions || {};
    var slots = Object.keys(userActions).sort(function (left, right) {
      return Number(left) - Number(right);
    });
    var warnings = diagnosticEvents.filter(function (event) { return event.level === "WARNING"; }).length;
    var errors = diagnosticEvents.filter(function (event) { return event.level === "ERROR"; }).length;
    var components = root && root.querySelectorAll ? root.querySelectorAll(".anki-component").length : 0;
    var lines = [
      "STATUS", errors + " error(s), " + warnings + " warning(s)", "",
      "CARD", "Side: " + side, "Components: " + components,
      "Active section: " + (activeSection ? debugComponentLabel(activeSection) : "none visible"), "",
      "USER ACTIONS"
    ];
    if (!slots.length) lines.push("(none configured)");
    slots.forEach(function (slot) {
      var name = "userJs" + slot;
      var ready = typeof window[name] === "function" && window[name] === userActionBridges[slot];
      var conflict = (api._userActionConflicts || []).some(function (message) {
        return message.indexOf(name) === 0;
      });
      lines.push(slot + ": " + userActions[slot] + " [" +
        (ready ? "BRIDGE READY" : conflict ? "CONFLICT" : "NOT INSTALLED") + "]");
    });
    lines.push("Last User Action: " +
      (interactionDebugLastUserAction || "no callback received yet"));
    var activeList = findActiveNavigationTarget("next");
    lines.push("Active list target: " +
      (activeList ? debugComponentLabel(activeList.component) +
        (activeList.scope ? " (scope: " + activeList.scope + ")" : " (Hint)") : "none"));
    lines.push("", "RECENT EVENTS");
    if (!diagnosticEvents.length) lines.push("No diagnostic events.");
    else diagnosticEvents.slice(-20).forEach(function (event) {
      var line = "[" + event.level + "] " + event.code + ": " + event.message;
      if (event.context) line += " (" + event.context + ")";
      lines.push(line);
    });
    interactionDebugSummary.textContent =
      "ATG DIAGNOSTICS | " + side + " | " + errors + " errors / " + warnings + " warnings";
    interactionDebugContent.textContent = lines.join("\n");
    interactionDebugPanel.hidden = !interactionDebugOpen;
  }

  function setInteractionDebugOpen(open) {
    interactionDebugOpen = Boolean(open);
    api._diagnosticsOpen = interactionDebugOpen;
    refreshInteractionDebug();
    if (!interactionDebugOpen && interactionDebugActiveSection) {
      removeDebugAttribute(interactionDebugActiveSection, "data-atg-debug-active");
    }
    return interactionDebugOpen;
  }

  api.openDiagnostics = function () { return setInteractionDebugOpen(true); };
  api.closeDiagnostics = function () { return setInteractionDebugOpen(false); };
  api.toggleDiagnostics = function () {
    return setInteractionDebugOpen(!interactionDebugOpen);
  };

  function bindDiagnosticErrorEvents() {
    if (api._diagnosticErrorEventsBound) return;
    api._diagnosticErrorEventsBound = true;
    if (typeof window.addEventListener !== "function") return;
    window.addEventListener("error", function (event) {
      api.reportDiagnostic("ERROR", "JAVASCRIPT_ERROR",
        event && event.message ? event.message : "Unhandled JavaScript error", {
          source: event && event.filename ? event.filename : "",
          line: event && event.lineno ? event.lineno : "",
          column: event && event.colno ? event.colno : ""
        });
    });
    window.addEventListener("unhandledrejection", function (event) {
      var reason = event && event.reason;
      api.reportDiagnostic("ERROR", "UNHANDLED_REJECTION",
        reason && reason.message ? reason.message :
          diagnosticText(reason, 180) || "Unhandled promise rejection");
    });
  }

  function scheduleInteractionRefresh(event) {
    if (event) interactionRefreshRecalculate = true;
    if (interactionRefreshPending) return;
    interactionRefreshPending = true;
    var callback = function () {
      interactionRefreshPending = false;
      var recalculate = interactionRefreshRecalculate;
      interactionRefreshRecalculate = false;
      refreshActiveSectionIndicator(recalculate);
      if (interactionDebugOpen) refreshInteractionDebug(false);
    };
    if (typeof window.requestAnimationFrame === "function") window.requestAnimationFrame(callback);
    else if (typeof window.setTimeout === "function") window.setTimeout(callback, 16);
    else callback();
  }

  function bindInteractionEvents() {
    if (interactionEventsBound) return;
    interactionEventsBound = true;
    api._interactionEventsBound = true;
    if (typeof window.addEventListener === "function") {
      window.addEventListener("scroll", scheduleInteractionRefresh, { passive: true });
      window.addEventListener("resize", scheduleInteractionRefresh);
    }
    if (typeof document.addEventListener === "function") {
      document.addEventListener("scroll", scheduleInteractionRefresh, true);
    }
    bindDiagnosticErrorEvents();
  }

  api.refreshInteractionDebug = refreshInteractionDebug;
  api.reportInteractionDiagnostic = api.reportDiagnostic;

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
          if (interactionDebugOpen) {
            interactionDebugLastUserAction =
              "slot " + slot + " (" + name + ") -> " + actionName + " : THREW " +
              (error && error.message ? error.message : "unknown error");
            api._diagnosticsLastUserAction = interactionDebugLastUserAction;
            refreshInteractionDebug();
          }
          throw error;
        }
        if (interactionDebugOpen) {
          interactionDebugLastUserAction =
            "slot " + slot + " (" + name + ") -> " + actionName +
            " : " + (result ? "SUCCESS" : "returned false (no target or boundary)");
          api._diagnosticsLastUserAction = interactionDebugLastUserAction;
          refreshInteractionDebug();
        }
        return result;
      };
      userActionBridges[slot] = bridge;
      window[name] = bridge;
    });

    bindInteractionEvents();
    setInteractionDebugOpen(api._interactionConfig.debug === true);

    if (typeof api.bindOnce === "function") {
      api.bindOnce(document, "keydown", "anki-interaction-keyboard", function (event) {
        if (!event || isEditableTarget(event.target)) return;
        if (event.key === "Escape" && interactionDebugOpen) {
          setInteractionDebugOpen(false);
          return;
        }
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

  api.configureInteractions({ keyboard: [], user_actions: {} });
})();
