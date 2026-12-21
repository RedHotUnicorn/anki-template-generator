/* Controller-friendly Categorize UI and Back-side result view. */
(function (root) {
  "use strict";

  var api = root.AnkiTemplateActivityUi = root.AnkiTemplateActivityUi || {};
  var stateApi = root.AnkiTemplateActivityState;
  var activityApi = root.AnkiTemplateActivity;
  function clone(value) {
    return JSON.parse(JSON.stringify(value));
  }

  function createController(attempt, key, storage, onChange) {
    if (!stateApi || typeof stateApi.validate !== "function") {
      return { valid: false, error: "Activity state runtime is unavailable." };
    }
    var checked = stateApi.validate(attempt);
    if (!checked.valid) {
      return { valid: false, error: "The saved Activity attempt is invalid." };
    }

    var state = clone(attempt);
    var questionIndex = 0;
    var groupIndex = 0;
    var view = "edit";

    function notify() {
      if (typeof onChange === "function") onChange(controller);
    }

    function persist(nextState) {
      if (!key) return { ok: true };
      return stateApi.save(key, nextState, storage);
    }

    function currentItem() {
      return state.items[questionIndex] || null;
    }

    function currentGroup() {
      return state.groups[groupIndex] || null;
    }

    function moveQuestion(delta) {
      if (view !== "edit" || (delta !== -1 && delta !== 1)) return false;
      var next = questionIndex + delta;
      if (next < 0 || next >= state.items.length) return false;
      questionIndex = next;
      if (groupIndex >= state.groups.length) groupIndex = Math.max(0, state.groups.length - 1);
      notify();
      return true;
    }

    function moveGroup(delta) {
      if (view !== "edit" || (delta !== -1 && delta !== 1)) return false;
      var next = groupIndex + delta;
      if (next < 0 || next >= state.groups.length) return false;
      groupIndex = next;
      notify();
      return true;
    }

    function toggleGroup(groupId) {
      if (view !== "edit") return false;
      var item = currentItem();
      if (!item || typeof groupId !== "string") return false;
      var groupPosition = state.groups.findIndex(function (group) { return group.id === groupId; });
      if (groupPosition < 0) return false;
      // A touch selection also becomes the controller's current focus.
      groupIndex = groupPosition;
      var selected = state.answers[item.id] || [];
      var nextIds = selected.indexOf(groupId) === -1
        ? selected.concat([groupId])
        : selected.filter(function (id) { return id !== groupId; });
      var updated = stateApi.setAnswer(state, item.id, nextIds);
      if (!updated.valid) return false;
      state = updated.state;
      var saved = persist(state);
      notify();
      return saved.ok;
    }

    function toggleFocusedGroup() {
      var group = currentGroup();
      return group ? toggleGroup(group.id) : false;
    }

    function toggleOverview() {
      view = view === "edit" ? "overview" : "edit";
      notify();
      return true;
    }

    function selectQuestion(index) {
      if (!Number.isInteger(index) || index < 0 || index >= state.items.length) return false;
      questionIndex = index;
      if (groupIndex >= state.groups.length) groupIndex = Math.max(0, state.groups.length - 1);
      view = "edit";
      notify();
      return true;
    }

    function isGroupSelected(groupId, item) {
      item = item || currentItem();
      return Boolean(item && (state.answers[item.id] || []).indexOf(groupId) !== -1);
    }

    var controller = {
      valid: true,
      moveQuestion: moveQuestion,
      moveGroup: moveGroup,
      toggleGroup: toggleGroup,
      toggleFocusedGroup: toggleFocusedGroup,
      toggleOverview: toggleOverview,
      selectQuestion: selectQuestion,
      getState: function () { return clone(state); },
      getQuestion: currentItem,
      getGroup: currentGroup,
      getQuestionIndex: function () { return questionIndex; },
      getGroupIndex: function () { return groupIndex; },
      getView: function () { return view; },
      isGroupSelected: isGroupSelected,
      getSelectedGroupIds: function (item) {
        item = item || currentItem();
        return item ? (state.answers[item.id] || []).slice() : [];
      }
    };
    return controller;
  }

  // AnkiMobile's native Bottom Bar overlays the bottom of its full-screen
  // WebView. The layout viewport therefore includes an area the learner cannot
  // see. Back results reserve this much space above the answer buttons.
  var RESULT_SCROLL_BOTTOM_INSET = 96;

  // Keep the focused panel inside the usable viewport. On AnkiMobile the
  // bottom inset compensates for the native answer bar; scrollBy is used
  // instead of scrollIntoView(false), which would align under that bar.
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

  function makeElement(doc, tag, className, text) {
    var node = doc.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function makeButton(doc, label, className, disabled, handler) {
    var button = makeElement(doc, "button", className, label);
    button.type = "button";
    button.disabled = Boolean(disabled);
    button.addEventListener("click", handler);
    return button;
  }

  function clear(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function fieldCarriers(host) {
    var result = Object.create(null);
    var nodes = host.querySelectorAll("[data-atg-activity-field]");
    for (var index = 0; index < nodes.length; index += 1) {
      var field = nodes[index].getAttribute("data-atg-activity-field");
      if (field && !Object.prototype.hasOwnProperty.call(result, field)) {
        result[field] = nodes[index].value || "";
      }
    }
    var cardType = host.querySelector("[data-atg-activity-card-type]");
    return { fields: result, cardType: cardType ? cardType.value || "" : "" };
  }

  function readConfig(host) {
    try {
      return JSON.parse(host.getAttribute("data-atg-activity-config") || "{}");
    } catch (error) {
      return null;
    }
  }

  function makeEnvironment(host, config) {
    var carrierData = fieldCarriers(host);
    var context = {
      version: 1,
      activity: config,
      fields: carrierData.fields,
      cardType: carrierData.cardType
    };
    var cardRoot = host.closest(".anki-component-card");
    var scope = "";
    if (cardRoot && cardRoot.className) {
      scope = String(cardRoot.className).split(/\s+/).filter(function (name) {
        return name.indexOf("atg-scope-") === 0;
      })[0] || "";
    }
    var contextHash = stateApi.signature(context);
    // Anki templates do not expose a portable native Card ID. This stable,
    // note-content-scoped identity is sufficient for the immediate Front/Back pair.
    var identity = {
      cardId: (scope || "atg-activity") + ":" + contextHash,
      activityId: config.id
    };
    return {
      data: {
        facts: carrierData.fields[config.facts_field] || "",
        factsField: config.facts_field,
        sourceDimensionField: config.source.dimension_field || null,
        sourceDimension: config.source.dimension_field
          ? carrierData.fields[config.source.dimension_field] || "" : "",
        targetDimensionField: config.target.dimension_field || null,
        targetDimension: config.target.dimension_field
          ? carrierData.fields[config.target.dimension_field] || "" : "",
        sourceDistractorsField: config.source.distractors_field || null,
        sourceDistractors: config.source.distractors_field
          ? carrierData.fields[config.source.distractors_field] || "" : "",
        targetDistractorsField: config.target.distractors_field || null,
        targetDistractors: config.target.distractors_field
          ? carrierData.fields[config.target.distractors_field] || "" : ""
      },
      context: context,
      identity: identity
    };
  }

  function showMessage(mount, title, detail) {
    clear(mount);
    var doc = mount.ownerDocument;
    var panel = makeElement(doc, "section", "atg-activity__message");
    panel.appendChild(makeElement(doc, "h3", "", title));
    if (detail) panel.appendChild(makeElement(doc, "p", "", detail));
    mount.appendChild(panel);
  }

  function groupForId(state, groupId) {
    return state.groups.find(function (entry) { return entry.id === groupId; }) ||
      { id: groupId, display: groupId };
  }

  function appendPresentation(parent, entry) {
    var doc = parent.ownerDocument;
    var display = entry && typeof entry.display === "string" ? entry.display : "";
    var wrapper = makeElement(doc, "span", "atg-activity__presentation");
    if (entry && typeof entry.rich === "string" && entry.rich.trim()) {
      // Rich fragments are authored in the user's Anki field, like ordinary template HTML.
      wrapper.className += " atg-activity__presentation--rich";
      wrapper.innerHTML = entry.rich;
      wrapper.setAttribute("aria-label", display);
    } else {
      wrapper.className += " atg-activity__presentation--text";
      wrapper.textContent = display;
    }
    parent.appendChild(wrapper);
    return wrapper;
  }

  function renderEdit(controller, mount, config) {
    clear(mount);
    var doc = mount.ownerDocument;
    var state = controller.getState();
    var question = controller.getQuestion();
    var questionIndex = controller.getQuestionIndex();
    var groupIndex = controller.getGroupIndex();
    var selectedIds = controller.getSelectedGroupIds();

    var header = makeElement(doc, "header", "atg-activity__header");
    header.appendChild(makeElement(
      doc, "div", "atg-activity__eyebrow",
      config.item_label + " → " + config.group_label
    ));
    var overviewButton = makeButton(
      doc, "Overview", "atg-activity__overview-button", false,
      function () { controller.toggleOverview(); }
    );
    overviewButton.setAttribute("aria-label", "Show overview of all assignments");
    header.appendChild(overviewButton);
    mount.appendChild(header);

    var prompt = makeElement(doc, "section", "atg-activity__question");
    var promptMeta = makeElement(doc, "div", "atg-activity__question-meta");
    promptMeta.appendChild(makeElement(
      doc, "div", "atg-activity__label", config.item_label
    ));

    var questionNavigation = makeElement(doc, "nav", "atg-activity__question-navigation");
    questionNavigation.setAttribute("aria-label", "Question navigation");
    var previousQuestion = makeButton(
      doc, "‹", "atg-activity__question-nav-button", questionIndex === 0,
      function () { controller.moveQuestion(-1); }
    );
    previousQuestion.setAttribute("aria-label", "Previous question");
    questionNavigation.appendChild(previousQuestion);

    var currentPosition = questionIndex + 1;
    var totalPosition = state.items.length;
    var currentPositionText = (currentPosition < 10 ? "0" : "") + currentPosition;
    var totalPositionText = (totalPosition < 10 ? "0" : "") + totalPosition;
    var position = makeElement(
      doc, "span", "atg-activity__question-position",
      currentPositionText + " / " + totalPositionText
    );
    position.setAttribute(
      "aria-label",
      "Question " + (questionIndex + 1) + " of " + state.items.length
    );
    questionNavigation.appendChild(position);

    var nextQuestion = makeButton(
      doc, "›", "atg-activity__question-nav-button",
      questionIndex >= state.items.length - 1,
      function () { controller.moveQuestion(1); }
    );
    nextQuestion.setAttribute("aria-label", "Next question");
    questionNavigation.appendChild(nextQuestion);
    promptMeta.appendChild(questionNavigation);
    prompt.appendChild(promptMeta);

    var questionTitle = makeElement(doc, "h2", "atg-activity__question-text");
    appendPresentation(questionTitle, question);
    prompt.appendChild(questionTitle);
    mount.appendChild(prompt);

    var pool = makeElement(doc, "section", "atg-activity__pool");
    pool.appendChild(makeElement(doc, "h3", "", config.group_label));
    var poolList = makeElement(doc, "div", "atg-activity__options");
    var focusedOption = null;
    state.groups.forEach(function (group, index) {
      var isSelected = selectedIds.indexOf(group.id) !== -1;
      var isFocused = index === groupIndex;
      var classes = ["atg-activity__option"];
      if (isSelected) classes.push("is-selected");
      if (isFocused) classes.push("is-focused");
      var button = makeButton(
        doc,
        "",
        classes.join(" "),
        false,
        function () { controller.toggleGroup(group.id); }
      );
      button.appendChild(makeElement(
        doc, "span", "atg-activity__option-marker", isSelected ? "✓" : ""
      ));
      appendPresentation(button, group);
      button.setAttribute("aria-pressed", isSelected ? "true" : "false");
      button.setAttribute("aria-current", isFocused ? "true" : "false");
      button.setAttribute(
        "aria-label",
        group.display + (isSelected ? ", selected" : ", not selected")
      );
      if (isFocused) focusedOption = button;
      poolList.appendChild(button);
    });
    pool.appendChild(poolList);
    mount.appendChild(pool);
    scrollFocusedElementIntoView(focusedOption);
  }

  function renderOverview(controller, mount, config) {
    clear(mount);
    var doc = mount.ownerDocument;
    var state = controller.getState();
    var activeIndex = controller.getQuestionIndex();

    var header = makeElement(doc, "header", "atg-activity__header");
    header.appendChild(makeElement(
      doc, "div", "atg-activity__eyebrow",
      config.item_label + " → " + config.group_label
    ));
    header.appendChild(makeButton(
      doc, "Back to editing", "atg-activity__overview-button", false,
      function () { controller.toggleOverview(); }
    ));
    mount.appendChild(header);

    var titleRow = makeElement(doc, "div", "atg-activity__overview-title-row");
    titleRow.appendChild(makeElement(doc, "h2", "atg-activity__title", "Overview"));
    titleRow.appendChild(makeElement(
      doc, "span", "atg-activity__counter",
      state.items.length + " questions"
    ));
    mount.appendChild(titleRow);

    var list = makeElement(doc, "div", "atg-activity__overview-list");
    state.items.forEach(function (item, index) {
      var ids = controller.getSelectedGroupIds(item);
      var row = makeButton(
        doc, "",
        "atg-activity__overview-row" + (index === activeIndex ? " is-current" : ""),
        false,
        function () { controller.selectQuestion(index); }
      );
      row.setAttribute("aria-current", index === activeIndex ? "true" : "false");
      row.setAttribute("aria-label", "Edit question " + item.display);

      var questionLine = makeElement(doc, "span", "atg-activity__overview-question-line");
      questionLine.appendChild(makeElement(
        doc, "span", "atg-activity__overview-index",
        (index + 1 < 10 ? "0" : "") + (index + 1)
      ));
      var questionContent = makeElement(doc, "span", "atg-activity__overview-question");
      appendPresentation(questionContent, item);
      questionLine.appendChild(questionContent);
      row.appendChild(questionLine);

      var answerList = makeElement(doc, "span", "atg-activity__overview-answers");
      if (ids.length) {
        ids.forEach(function (id) {
          var answer = makeElement(doc, "span", "atg-activity__overview-answer");
          answer.appendChild(makeElement(doc, "span", "atg-activity__overview-answer-marker", "↳"));
          appendPresentation(answer, groupForId(state, id));
          answerList.appendChild(answer);
        });
      } else {
        answerList.appendChild(makeElement(
          doc, "span", "atg-activity__empty", "No categories assigned"
        ));
      }
      row.appendChild(answerList);
      list.appendChild(row);
    });
    mount.appendChild(list);
    mount.setAttribute("data-atg-activity-view", "overview");
  }

  function renderFrontController(controller, mount, config) {
    mount.setAttribute("data-atg-activity-view", controller.getView());
    if (controller.getView() === "overview") renderOverview(controller, mount, config);
    else renderEdit(controller, mount, config);
  }

  function registerGlobalAction(name, handler) {
    var interactions = root.AnkiTemplate;
    if (!interactions || typeof interactions.registerGlobalAction !== "function") {
      return false;
    }
    return interactions.registerGlobalAction(name, handler);
  }

  function currentFrontController() {
    if (!root.document) return null;
    var cardRoot = root.document.querySelector(".anki-component-card--front");
    if (!cardRoot || typeof cardRoot.querySelector !== "function") return null;
    var host = cardRoot.querySelector("[data-atg-categorize]");
    return host && host._atgActivityController || null;
  }

  function currentBackResultController() {
    if (!root.document) return null;
    var cardRoot = root.document.querySelector(".anki-component-card--back");
    if (!cardRoot || typeof cardRoot.querySelectorAll !== "function") return null;
    var hosts = cardRoot.querySelectorAll("[data-atg-categorize-reveal]");
    for (var index = 0; index < hosts.length; index += 1) {
      if (hosts[index]._atgActivityResultsController) {
        return hosts[index]._atgActivityResultsController;
      }
    }
    return null;
  }

  function activeAction(method, argument) {
    var controller = currentFrontController();
    if (!controller || controller.getView() !== "edit") return false;
    return controller[method](argument);
  }

  // The same Up/Down slots focus answer choices on Front and result cards on Back.
  function activeGroupAction(delta) {
    var backController = currentBackResultController();
    if (backController) return backController.moveResult(delta);
    return activeAction("moveGroup", delta);
  }

  registerGlobalAction("activity.group_previous", function () {
    return activeGroupAction(-1);
  });
  registerGlobalAction("activity.group_next", function () {
    return activeGroupAction(1);
  });
  registerGlobalAction("activity.question_previous", function () {
    return activeAction("moveQuestion", -1);
  });
  registerGlobalAction("activity.question_next", function () {
    return activeAction("moveQuestion", 1);
  });
  registerGlobalAction("activity.answer_toggle", function () {
    return activeAction("toggleFocusedGroup");
  });
  registerGlobalAction("activity.overview_toggle", function () {
    var controller = currentFrontController();
    return controller ? controller.toggleOverview() : false;
  });

  function initializeFront(host) {
    var config = readConfig(host);
    var mount = host.querySelector("[data-atg-activity-mount]");
    if (!config || !mount) {
      if (mount) showMessage(mount, "Activity configuration error", "The embedded configuration could not be read.");
      return;
    }
    var environment = makeEnvironment(host, config);
    var parsed = activityApi.parse(environment.data);
    if (!parsed.valid) {
      showMessage(mount, "Activity data error", parsed.errors.map(function (entry) {
        return entry.message;
      }).join(" "));
      return;
    }
    var model = activityApi.buildDirectionModel(parsed, config.direction);
    if (!model.valid) {
      showMessage(mount, "Activity direction error", model.errors.map(function (entry) {
        return entry.message;
      }).join(" "));
      return;
    }
    var selection = activityApi.select(model, config.selection);
    if (!selection.valid) {
      showMessage(mount, "Activity selection error", selection.errors.map(function (entry) {
        return entry.message;
      }).join(" "));
      return;
    }
    var started = stateApi.begin(
      selection, environment.identity, environment.context
    );
    if (!started.ok || !started.persisted) {
      showMessage(
        mount,
        "Could not start Activity",
        "Anki storage is unavailable or the attempt could not be saved. The exercise was not started."
      );
      return;
    }
    var controller = createController(started.state, started.key, null, function (nextController) {
      renderFrontController(nextController, mount, config);
    });
    if (!controller.valid) {
      showMessage(mount, "Activity state error", controller.error);
      return;
    }
    host._atgActivityController = controller;
    renderFrontController(controller, mount, config);
  }

  function resultLabel(status) {
    return {
      correct: "Correct",
      partial: "Partially correct",
      incorrect: "Incorrect",
      unanswered: "Unanswered"
    }[status] || status;
  }

  function renderBack(host) {
    var config = readConfig(host);
    var mount = host.querySelector("[data-atg-activity-mount]");
    if (!config || !mount) {
      if (mount) showMessage(mount, "Activity configuration error", "The embedded configuration could not be read.");
      return;
    }
    var environment = makeEnvironment(host, config);
    var restored = stateApi.restore(environment.identity, environment.context);
    if (!restored.ok) {
      showMessage(
        mount,
        "Activity attempt could not be restored",
        "Reason: " + restored.reason + ". Return to the card front and start a new attempt."
      );
      return;
    }
    var evaluated = stateApi.evaluate(restored.state);
    if (!evaluated.valid) {
      showMessage(mount, "Activity result error", evaluated.errors.map(function (entry) {
        return entry.message;
      }).join(" "));
      return;
    }

    clear(mount);
    var doc = mount.ownerDocument;
    var summary = evaluated.summary;
    var groupCount = restored.state.groups.length;
    var results = makeElement(doc, "section", "atg-activity__results");
    if (groupCount > 8) results.className += " atg-activity__results--many-groups";
    results.setAttribute("data-atg-group-count", String(groupCount));

    var summaryPanel = makeElement(doc, "header", "atg-activity__result-summary");
    summaryPanel.appendChild(makeElement(doc, "h2", "atg-activity__results-title", "Results"));
    summaryPanel.appendChild(makeElement(
      doc, "p", "atg-activity__result-summary-copy",
      summary.correctItems + " correct · " + summary.partialItems + " partial · " +
      summary.incorrectItems + " incorrect · " + summary.unansweredItems + " unanswered"
    ));
    results.appendChild(summaryPanel);

    var legend = makeElement(doc, "div", "atg-activity__result-legend");
    legend.setAttribute("aria-label", "Result markers");
    [
      ["✓", "is-matched", "Selected · correct"],
      ["＋", "is-missed", "Missed · correct"],
      ["×", "is-extra", "Selected · extra"],
      ["·", "is-neutral", "Not selected"]
    ].forEach(function (entry) {
      var item = makeElement(doc, "span", "atg-activity__legend-item");
      item.appendChild(makeElement(
        doc, "span", "atg-activity__legend-marker " + entry[1], entry[0]
      ));
      item.appendChild(makeElement(doc, "span", "atg-activity__legend-label", entry[2]));
      legend.appendChild(item);
    });
    results.appendChild(legend);

    var hierarchy = makeElement(doc, "div", "atg-activity__result-hierarchy");
    var resultRows = [];
    evaluated.items.forEach(function (itemResult, index) {
      var item = restored.state.items[index];
      var panel = makeElement(
        doc,
        "section",
        "atg-activity__result-item status-" + itemResult.status
      );
      panel.setAttribute("data-atg-result-item", item.id);

      var heading = makeElement(doc, "div", "atg-activity__result-heading");
      var questionName = makeElement(doc, "h3", "atg-activity__result-question-name");
      appendPresentation(questionName, item);
      heading.appendChild(questionName);
      heading.appendChild(makeElement(
        doc, "span", "atg-activity__result-status", resultLabel(itemResult.status)
      ));
      panel.appendChild(heading);

      var relations = makeElement(doc, "div", "atg-activity__result-relations");
      var neutralGroups = [];

      function appendRelation(group, relation, marker, label) {
        var row = makeElement(
          doc, "div", "atg-activity__relation is-" + relation
        );
        row.setAttribute("data-state", relation);
        row.setAttribute("aria-label", group.display + ": " + label);
        row.appendChild(makeElement(
          doc, "span", "atg-activity__relation-marker", marker
        ));
        var name = makeElement(doc, "span", "atg-activity__relation-name");
        appendPresentation(name, group);
        row.appendChild(name);
        row.appendChild(makeElement(
          doc, "span", "atg-activity__relation-state", label
        ));
        relations.appendChild(row);
      }

      restored.state.groups.forEach(function (group) {
        if (itemResult.matchedGroupIds.indexOf(group.id) !== -1) {
          appendRelation(group, "matched", "✓", "Selected · correct");
        } else if (itemResult.missingGroupIds.indexOf(group.id) !== -1) {
          appendRelation(group, "missed", "＋", "Missed · correct");
        } else if (itemResult.incorrectGroupIds.indexOf(group.id) !== -1) {
          appendRelation(group, "extra", "×", "Selected · extra");
        } else {
          neutralGroups.push(group);
        }
      });

      if (neutralGroups.length) {
        var neutralRow = makeElement(
          doc, "div", "atg-activity__relation is-neutral"
        );
        neutralRow.setAttribute("data-state", "neutral");
        neutralRow.appendChild(makeElement(
          doc, "span", "atg-activity__relation-marker", "·"
        ));
        neutralRow.appendChild(makeElement(
          doc, "span", "atg-activity__relation-name", "Not selected"
        ));
        var neutralValues = makeElement(
          doc, "span", "atg-activity__neutral-values"
        );
        neutralGroups.forEach(function (group, groupIndex) {
          if (groupIndex > 0) {
            neutralValues.appendChild(makeElement(
              doc, "span", "atg-activity__neutral-separator", ", "
            ));
          }
          var value = makeElement(doc, "span", "atg-activity__neutral-value");
          appendPresentation(value, group);
          neutralValues.appendChild(value);
        });
        neutralRow.appendChild(neutralValues);
        neutralRow.setAttribute(
          "aria-label",
          neutralGroups.map(function (group) { return group.display; }).join(", ") +
            ": Not selected"
        );
        relations.appendChild(neutralRow);
      }

      panel.appendChild(relations);
      hierarchy.appendChild(panel);
      resultRows.push(panel);
    });
    results.appendChild(hierarchy);

    // Matrix is useful for cross-question comparison, but remains secondary.
    var disclosure = makeElement(doc, "details", "atg-activity__matrix-disclosure");
    disclosure.appendChild(makeElement(
      doc, "summary", "atg-activity__matrix-disclosure-summary",
      "Matrix overview"
    ));

    var matrix = makeElement(doc, "table", "atg-activity__result-matrix");
    matrix.setAttribute("aria-label", "Results by " + (config.group_label || "category"));
    var caption = makeElement(
      doc, "caption", "atg-activity__sr-only",
      "Each row is a question. Each column is a category and shows the submitted relation state."
    );
    matrix.appendChild(caption);

    var head = makeElement(doc, "thead", "");
    var headerRow = makeElement(doc, "tr", "");
    var questionHeader = makeElement(
      doc, "th", "atg-activity__matrix-question-heading",
      config.item_label || "Question"
    );
    questionHeader.setAttribute("scope", "col");
    headerRow.appendChild(questionHeader);
    restored.state.groups.forEach(function (group) {
      var groupHeader = makeElement(doc, "th", "atg-activity__matrix-group-heading");
      groupHeader.setAttribute("scope", "col");
      groupHeader.setAttribute("aria-label", group.display);
      appendPresentation(groupHeader, group);
      headerRow.appendChild(groupHeader);
    });
    head.appendChild(headerRow);
    matrix.appendChild(head);

    var body = makeElement(doc, "tbody", "");
    evaluated.items.forEach(function (itemResult, index) {
      var item = restored.state.items[index];
      var row = makeElement(
        doc, "tr", "atg-activity__matrix-row status-" + itemResult.status
      );
      row.setAttribute("data-atg-matrix-item", item.id);

      var questionCell = makeElement(doc, "th", "atg-activity__matrix-question");
      questionCell.setAttribute("scope", "row");
      var questionCellName = makeElement(
        doc, "span", "atg-activity__matrix-question-name"
      );
      appendPresentation(questionCellName, item);
      questionCell.appendChild(questionCellName);
      questionCell.appendChild(makeElement(
        doc, "span", "atg-activity__matrix-status", resultLabel(itemResult.status)
      ));
      row.appendChild(questionCell);

      restored.state.groups.forEach(function (group) {
        var relation;
        var marker;
        var stateLabel;
        if (itemResult.matchedGroupIds.indexOf(group.id) !== -1) {
          relation = "matched";
          marker = "✓";
          stateLabel = "Selected and correct";
        } else if (itemResult.missingGroupIds.indexOf(group.id) !== -1) {
          relation = "missed";
          marker = "＋";
          stateLabel = "Correct relation, not selected";
        } else if (itemResult.incorrectGroupIds.indexOf(group.id) !== -1) {
          relation = "extra";
          marker = "×";
          stateLabel = "Selected but extra";
        } else {
          relation = "neutral";
          marker = "·";
          stateLabel = "Not selected";
        }

        var cell = makeElement(doc, "td", "atg-activity__result-cell is-" + relation);
        cell.setAttribute("data-group-label", group.display);
        cell.setAttribute("data-state", relation);
        cell.setAttribute("aria-label", group.display + ": " + stateLabel);
        cell.appendChild(makeElement(
          doc, "span", "atg-activity__result-cell-marker", marker
        ));
        row.appendChild(cell);
      });
      body.appendChild(row);
    });
    matrix.appendChild(body);
    disclosure.appendChild(matrix);
    results.appendChild(disclosure);
    mount.appendChild(results);

    // Keep the existing document-height allowance for AnkiMobile's native
    // Bottom Bar. Result navigation focuses the primary question hierarchy.
    var scrollClearance = makeElement(doc, "div", "atg-activity__result-scroll-clearance");
    scrollClearance.setAttribute("aria-hidden", "true");
    mount.appendChild(scrollClearance);

    var resultsController = createResultController(resultRows, {
      bottomInset: RESULT_SCROLL_BOTTOM_INSET
    });
    if (resultsController.valid) host._atgActivityResultsController = resultsController;
    mount.setAttribute("data-atg-activity-view", "results");
  }
  function initialize() {
    if (!root.document || !stateApi || !activityApi) return;
    root.document.querySelectorAll("[data-atg-categorize]").forEach(initializeFront);
    root.document.querySelectorAll("[data-atg-categorize-reveal]").forEach(renderBack);
  }

  api.createController = createController;
  api.createResultController = createResultController;
  api.initialize = initialize;
  api.resultLabel = resultLabel;
  initialize();
})(typeof window !== "undefined" ? window : globalThis);
