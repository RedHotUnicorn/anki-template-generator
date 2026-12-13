(function () {
  var api = window.AnkiTemplate = window.AnkiTemplate || {};

  function parsePattern(value) {
    var source = String(value || "").trim();
    if (!source) throw new Error("Поле с регулярным выражением пустое.");

    var flags = "";
    if (source.charAt(0) === "/") {
      var escaped = false;
      var inClass = false;
      var closing = -1;
      for (var i = 1; i < source.length; i += 1) {
        var character = source.charAt(i);
        if (escaped) {
          escaped = false;
        } else if (character === "\\") {
          escaped = true;
        } else if (character === "[") {
          inClass = true;
        } else if (character === "]") {
          inClass = false;
        } else if (character === "/" && !inClass) {
          closing = i;
        }
      }
      if (closing < 0) throw new Error("Не найдена закрывающая '/' у регулярного выражения.");
      flags = source.slice(closing + 1);
      source = source.slice(1, closing);
    }

    if (/[^imsu]/.test(flags)) {
      throw new Error("Поддерживаются только флаги i, m, s и u.");
    }
    if (new Set(flags.split("")).size !== flags.length) {
      throw new Error("Флаг регулярного выражения указан повторно.");
    }
    return { source: source, flags: flags };
  }

  function matchesEntireInput(patternValue, answer) {
    var parsed = parsePattern(patternValue);
    var expression = new RegExp(parsed.source, parsed.flags);
    var match = expression.exec(String(answer));
    return Boolean(match && match.index === 0 && match[0].length === String(answer).length);
  }

  function safeStorageSet(key, value) {
    if (!key) return false;
    try {
      var storage = window.localStorage;
      if (!storage || typeof storage.setItem !== "function") return false;
      storage.setItem(key, String(value));
      return true;
    } catch (error) {
      return false;
    }
  }

  function safeStorageGet(key) {
    if (!key) return null;
    try {
      var storage = window.localStorage;
      if (!storage || typeof storage.getItem !== "function") return null;
      var value = storage.getItem(key);
      return value === undefined ? null : value;
    } catch (error) {
      return null;
    }
  }

  function safeStorageRemove(key) {
    if (!key) return false;
    try {
      var storage = window.localStorage;
      if (!storage || typeof storage.removeItem !== "function") return false;
      storage.removeItem(key);
      return true;
    } catch (error) {
      return false;
    }
  }

  function bindAnswerInput(input, storageKey) {
    if (!input || !storageKey || typeof input.addEventListener !== "function") return false;
    safeStorageRemove(storageKey);
    input.addEventListener("input", function () {
      safeStorageSet(storageKey, input.value);
    });
    return true;
  }

  function checkStoredAnswer(pattern, storageKey) {
    var answer = safeStorageGet(storageKey);
    safeStorageRemove(storageKey);
    if (answer === null || String(answer).trim() === "") return "incorrect";
    try {
      return matchesEntireInput(pattern, answer) ? "correct" : "incorrect";
    } catch (error) {
      return "error";
    }
  }

  function setQuestionVisibility(questions, selectedIndex) {
    questions.forEach(function (question, index) {
      question.hidden = index !== selectedIndex;
    });
  }

  function selectOneQuestion(container, storageKey) {
    if (!container || typeof container.querySelectorAll !== "function") return -1;
    var questions = container.querySelectorAll(".anki-field-list__item--question");
    if (!questions || !questions.length) return -1;
    var selectedIndex = Math.floor(Math.random() * questions.length);
    if (storageKey && !safeStorageSet(storageKey, selectedIndex)) {
      selectedIndex = 0;
    }
    setQuestionVisibility(questions, selectedIndex);
    return selectedIndex;
  }

  function restoreQuestionSelection(container, storageKey) {
    if (!container || typeof container.querySelectorAll !== "function") return -1;
    var questions = container.querySelectorAll(".anki-field-list__item--question");
    if (!questions || !questions.length) return -1;
    var storedIndex = safeStorageGet(storageKey);
    var parsedIndex = storedIndex === null ? NaN : Number(storedIndex);
    var selectedIndex = storedIndex !== null && String(storedIndex).trim() !== "" &&
      isFinite(parsedIndex) ? parsedIndex : 0;
    if (!isFinite(selectedIndex) || selectedIndex < 0 ||
        Math.floor(selectedIndex) !== selectedIndex || selectedIndex >= questions.length) {
      selectedIndex = 0;
    }
    setQuestionVisibility(questions, selectedIndex);
    return selectedIndex;
  }

  function renderRegexInputs(root) {
    if (!root || typeof root.querySelectorAll !== "function") return;
    root.querySelectorAll("[data-anki-regex-input]").forEach(function (container) {
      if (container.getAttribute("data-anki-regex-processed") === "true") return;
      var input = container.querySelector("[data-anki-regex-answer]");
      if (!input) return;

      var questions = container.querySelector("[data-anki-random-question]");
      if (questions) {
        selectOneQuestion(
          questions,
          container.getAttribute("data-anki-question-storage-key")
        );
      }

      bindAnswerInput(
        input,
        container.getAttribute("data-anki-answer-storage-key")
      );
      container.setAttribute("data-anki-regex-processed", "true");
    });
  }

  function renderAnswerReveals(root) {
    if (!root || typeof root.querySelectorAll !== "function") return;
    root.querySelectorAll("[data-anki-answer-reveal]").forEach(function (container) {
      if (container.getAttribute("data-anki-answer-reveal-processed") === "true") return;
      var questions = container.querySelector("[data-anki-answer-question-list]");
      if (questions) {
        restoreQuestionSelection(
          questions,
          container.getAttribute("data-anki-question-storage-key")
        );
      }
      var pattern = container.querySelector("[data-anki-answer-pattern]");
      var result = container.querySelector("[data-anki-answer-result]");
      if (pattern && result) {
        var state = checkStoredAnswer(
          pattern.textContent,
          container.getAttribute("data-anki-answer-storage-key")
        );
        var labels = {
          correct: "Answer matches the expected pattern",
          incorrect: "Answer does not match the expected pattern",
          error: "Regular expression could not be evaluated"
        };
        result.textContent = "";
        result.setAttribute("data-state", state);
        var card = container.parentNode;
        while (card && !(card.classList && card.classList.contains("anki-component-card"))) {
          card = card.parentNode;
        }
        var term = card && card.querySelector
          ? card.querySelector(".anki-component--term")
          : null;
        if (term) term.setAttribute("data-answer-state", state);
        result.setAttribute("aria-label", labels[state] || labels.error);
      }
      container.setAttribute("data-anki-answer-reveal-processed", "true");
    });
  }

  api.parseRegexPattern = parsePattern;
  api.matchesEntireInput = matchesEntireInput;
  api.safeStorageSet = safeStorageSet;
  api.safeStorageGet = safeStorageGet;
  api.safeStorageRemove = safeStorageRemove;
  api.bindAnswerInput = bindAnswerInput;
  api.checkStoredAnswer = checkStoredAnswer;
  api.selectOneQuestion = selectOneQuestion;
  api.restoreQuestionSelection = restoreQuestionSelection;
  api.renderRegexInputs = renderRegexInputs;
  api.renderAnswerReveals = renderAnswerReveals;
  renderRegexInputs(document);
  renderAnswerReveals(document);
})();
