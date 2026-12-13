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

  function selectOneQuestion(container) {
    if (!container || typeof container.querySelectorAll !== "function") return -1;
    var questions = container.querySelectorAll(".anki-field-list__item--question");
    if (!questions || !questions.length) return -1;
    var selectedIndex = Math.floor(Math.random() * questions.length);
    questions.forEach(function (question, index) {
      question.hidden = index !== selectedIndex;
    });
    return selectedIndex;
  }

  function renderRegexInputs(root) {
    if (!root || typeof root.querySelectorAll !== "function") return;
    root.querySelectorAll("[data-anki-regex-input]").forEach(function (container) {
      if (container.getAttribute("data-anki-regex-processed") === "true") return;
      var source = container.querySelector("[data-anki-regex-source]");
      var form = container.querySelector("[data-anki-regex-form]");
      var input = container.querySelector("[data-anki-regex-answer]");
      var result = container.querySelector("[data-anki-regex-result]");
      if (!source || !form || !input || !result) return;

      var questions = container.querySelector("[data-anki-random-question]");
      if (questions) selectOneQuestion(questions);

      form.addEventListener("submit", function (event) {
        event.preventDefault();
        try {
          if (matchesEntireInput(source.textContent, input.value)) {
            result.textContent = "Правильно!";
            result.setAttribute("data-state", "correct");
          } else {
            result.textContent = "Неверно. Попробуйте ещё раз.";
            result.setAttribute("data-state", "incorrect");
          }
        } catch (error) {
          result.textContent = "Ошибка регулярного выражения: " + error.message;
          result.setAttribute("data-state", "error");
        }
      });
      container.setAttribute("data-anki-regex-processed", "true");
    });
  }

  api.parseRegexPattern = parsePattern;
  api.matchesEntireInput = matchesEntireInput;
  api.selectOneQuestion = selectOneQuestion;
  api.renderRegexInputs = renderRegexInputs;
  renderRegexInputs(document);
})();
