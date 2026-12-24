/* Generic Component Mode v4 Content and Presentation runtime. */
(function (root) {
  "use strict";

  function warn(code, message, context) {
    var api = root.AnkiTemplate;
    if (api && typeof api.reportDiagnostic === "function") {
      api.reportDiagnostic("WARNING", code, message, context || {});
    } else if (root.console && typeof root.console.warn === "function") {
      root.console.warn("Anki Template Generator v4 [" + code + "]: " + message);
    }
  }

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

  function splitList(sourceValue, separator) {
    var input = String(sourceValue == null ? "" : sourceValue);
    if (typeof separator !== "string" || separator.length === 0) {
      throw new Error("List separator must be a non-empty string.");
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
        current = openHtmlTags.map(function (tag) { return tag.raw; }).join("");
        index += separator.length;
      } else if (input.charAt(index) === "<") {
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

  function splitTable(sourceValue, rowSeparator, columnSeparator) {
    if (typeof rowSeparator !== "string" || rowSeparator.length === 0) {
      throw new Error("Table row separator must be a non-empty string.");
    }
    if (typeof columnSeparator !== "string" || columnSeparator.length === 0) {
      throw new Error("Table column separator must be a non-empty string.");
    }
    var tokenizer = root.AnkiTemplateTableTokenizer;
    if (!tokenizer || typeof tokenizer.split !== "function") {
      throw new Error("The shared Table tokenizer is not loaded.");
    }
    return tokenizer.split(sourceValue, rowSeparator, columnSeparator);
  }

  function decodeTableText(value) {
    var source = String(value == null ? "" : value);
    if (!root.document || typeof root.document.createElement !== "function") {
      return source;
    }
    var textarea = root.document.createElement("textarea");
    textarea.innerHTML = source.replace(/<\/textarea/gi, "&lt;/textarea");
    return textarea.value;
  }

  function numberParts(value) {
    var text = String(value).trim();
    if (!/^[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?$/.test(text)) {
      throw new Error("expected a finite number, found " + JSON.stringify(text));
    }
    var negative = text.charAt(0) === "-";
    if (text.charAt(0) === "-" || text.charAt(0) === "+") text = text.slice(1);
    var exponentParts = text.split(/[eE]/);
    var exponent = exponentParts.length > 1 ? Number(exponentParts[1]) : 0;
    if (!Number.isSafeInteger(exponent)) {
      throw new Error("numeric exponent is outside the supported range.");
    }
    var mantissa = exponentParts[0].split(".");
    var fractionLength = mantissa.length > 1 ? mantissa[1].length : 0;
    var digits = (mantissa[0] + (mantissa[1] || "")).replace(/^0+/, "");
    if (digits === "") return { sign: 0, digits: "0", order: 0 };
    var sign = negative ? -1 : 1;
    var order = digits.length + exponent - fractionLength;
    return { sign: sign, digits: digits, order: order };
  }

  function compareNumbers(left, right) {
    var a = numberParts(left);
    var b = numberParts(right);
    if (a.sign !== b.sign) return a.sign < b.sign ? -1 : 1;
    if (a.sign === 0) return 0;
    if (a.order !== b.order) {
      var magnitude = a.order < b.order ? -1 : 1;
      return a.sign < 0 ? -magnitude : magnitude;
    }
    var length = Math.max(a.digits.length, b.digits.length);
    for (var index = 0; index < length; index += 1) {
      var leftDigit = index < a.digits.length ? a.digits.charAt(index) : "0";
      var rightDigit = index < b.digits.length ? b.digits.charAt(index) : "0";
      if (leftDigit !== rightDigit) {
        var result = leftDigit < rightDigit ? -1 : 1;
        return a.sign < 0 ? -result : result;
      }
    }
    return 0;
  }

  function parseTable(sourceValue, columns, rowSeparator, columnSeparator) {
    if (!Array.isArray(columns) || columns.length === 0) {
      throw new Error("Table must declare at least one column.");
    }
    var seen = {};
    columns.forEach(function (column) {
      if (!column || typeof column.name !== "string" ||
          !/^[A-Za-z][A-Za-z0-9_]*$/.test(column.name) || seen[column.name]) {
        throw new Error("Table column descriptors must have unique identifier names.");
      }
      if (["text", "boolean", "number"].indexOf(column.type || "text") === -1) {
        throw new Error("Unsupported Table column type for " + column.name + ".");
      }
      seen[column.name] = true;
    });

    var tokenized = splitTable(sourceValue, rowSeparator, columnSeparator);
    return tokenized.map(function (cells, rowIndex) {
      if (cells.length !== columns.length) {
        throw new Error(
          "Table row " + (rowIndex + 1) + " has " + cells.length +
          " cells; expected " + columns.length + "."
        );
      }
      var row = {};
      columns.forEach(function (column, index) {
        var type = column.type || "text";
        var value = decodeTableText(cells[index]);
        if (type === "boolean") {
          var lowered = value.toLowerCase();
          if (lowered !== "true" && lowered !== "false") {
            throw new Error(
              "Table row " + (rowIndex + 1) + " column " + column.name +
              " must be 'true' or 'false'."
            );
          }
          row[column.name] = lowered === "true";
        } else if (type === "number") {
          numberParts(value);
          row[column.name] = value;
        } else {
          row[column.name] = value;
        }
      });
      return row;
    });
  }

  function shuffle(items, random) {
    var result = items.slice();
    var randomValue = typeof random === "function" ? random : Math.random;
    for (var index = result.length - 1; index > 0; index -= 1) {
      var target = Math.floor(randomValue() * (index + 1));
      var current = result[index];
      result[index] = result[target];
      result[target] = current;
    }
    return result;
  }

  function compareText(left, right) {
    var a = String(left).toLowerCase();
    var b = String(right).toLowerCase();
    if (a < b) return -1;
    if (a > b) return 1;
    return 0;
  }

  function orderItems(items, order, columns, random) {
    var result = items.slice();
    if (order === "random") return shuffle(result, random);
    if (!order || order === "original") return result;
    if (typeof order !== "object" || typeof order.by !== "string") {
      throw new Error("Unsupported Table sort order.");
    }
    var descriptor = (columns || []).filter(function (column) {
      return column.name === order.by;
    })[0];
    if (!descriptor) throw new Error("Sort column " + order.by + " does not exist.");
    var direction = order.direction === "desc" ? -1 : 1;
    result.sort(function (left, right) {
      var a = left[order.by];
      var b = right[order.by];
      var comparison;
      if ((descriptor.type || "text") === "number") {
        comparison = compareNumbers(a, b);
      } else if ((descriptor.type || "text") === "boolean") {
        comparison = a === b ? 0 : (a ? 1 : -1);
      } else {
        comparison = compareText(a, b);
      }
      return comparison * direction;
    });
    return result;
  }

  function preparePresentation(items, presentation, columns, random) {
    var settings = presentation || {};
    var mode = settings.mode || "expand";
    if (["all", "limit", "expand", "step"].indexOf(mode) === -1) {
      throw new Error("Unsupported presentation mode " + mode + ".");
    }
    var ordered = orderItems(items, settings.order || "original", columns, random);
    var total = ordered.length;
    var displayLimit = null;
    var initialVisible = 1;

    if (mode === "limit") {
      if (!Number.isInteger(settings.limit) || settings.limit < 1) {
        throw new Error("Limit presentation requires a positive integer limit.");
      }
      displayLimit = settings.limit;
    } else if (mode === "expand") {
      if (!Number.isInteger(settings.initial_visible || 1) ||
          (settings.initial_visible || 1) < 1) {
        throw new Error("Expand presentation requires a positive initial_visible.");
      }
      initialVisible = settings.initial_visible || 1;
      if (settings.display_limit !== undefined) {
        if (!Number.isInteger(settings.display_limit) ||
            settings.display_limit < initialVisible) {
          throw new Error("display_limit must be at least initial_visible.");
        }
        displayLimit = settings.display_limit;
      }
    }

    var itemCount = displayLimit === null ? total : Math.min(displayLimit, total);
    var visibleCount;
    if (mode === "expand") visibleCount = Math.min(initialVisible, itemCount);
    else if (mode === "step") visibleCount = Math.min(1, itemCount);
    else visibleCount = itemCount;

    return {
      mode: mode,
      items: ordered.slice(0, itemCount),
      total: total,
      visibleCount: visibleCount,
      hasOverflow: mode === "expand" && itemCount > visibleCount,
      showColumns: Array.isArray(settings.show_columns) ? settings.show_columns.slice() : null
    };
  }

  function tableColumns(columns, showColumns) {
    if (!Array.isArray(showColumns)) return columns.slice();
    var lookup = {};
    columns.forEach(function (column) { lookup[column.name] = column; });
    return showColumns.map(function (name) {
      if (!lookup[name]) throw new Error("Visible Table column " + name + " does not exist.");
      return lookup[name];
    });
  }

  function clear(element) {
    while (element.firstChild) element.removeChild(element.firstChild);
  }

  function renderList(node, config, rawSource) {
    var items = splitList(rawSource, config.separator || "|");
    var prepared = preparePresentation(items, config.presentation, null);
    if (prepared.items.length === 0) {
      node.setAttribute("hidden", "hidden");
      return;
    }
    var output = node.querySelector("[data-atg-v4-output]");
    if (!output) throw new Error("Content output slot is missing.");
    var controls = node.querySelector("[data-atg-v4-controls]");
    clear(output);
    if (controls) clear(controls);

    var list = root.document.createElement("ul");
    list.className = "atg-v4-content__list";
    list.setAttribute("aria-live", "polite");
    output.appendChild(list);

    function draw(visibleCount) {
      clear(list);
      prepared.items.forEach(function (item, index) {
        if (index >= visibleCount) return;
        var listItem = root.document.createElement("li");
        listItem.className = "atg-v4-content__item";
        listItem.innerHTML = item;
        list.appendChild(listItem);
      });
    }

    function registerActiveListActions(previous, next) {
      list.setAttribute("data-anki-list", "true");
      list.setAttribute("data-anki-action-scope", "atg-v4-content-list");
      var interactionApi = root.AnkiTemplate;
      if (!interactionApi || typeof interactionApi.registerAction !== "function") return;
      interactionApi.registerAction(list, "atg-v4-content-list.previous", previous);
      interactionApi.registerAction(list, "atg-v4-content-list.next", next);
    }

    if (prepared.mode === "step") {
      var current = 0;
      var previousButton = null;
      var nextButton = null;
      var counter = null;
      draw(1);
      if (prepared.items.length > 1 && controls) {
        previousButton = root.document.createElement("button");
        previousButton.type = "button";
        previousButton.className = "atg-v4-content__previous";
        previousButton.textContent = "Previous";
        previousButton.setAttribute("aria-label", "Previous item");
        nextButton = root.document.createElement("button");
        nextButton.type = "button";
        nextButton.className = "atg-v4-content__next";
        nextButton.textContent = "Next";
        nextButton.setAttribute("aria-label", "Next item");
        counter = root.document.createElement("span");
        counter.className = "atg-v4-content__counter";
        counter.setAttribute("aria-live", "polite");
        function updateStep() {
          clear(list);
          var item = root.document.createElement("li");
          item.className = "atg-v4-content__item";
          item.innerHTML = prepared.items[current];
          list.appendChild(item);
          previousButton.disabled = current === 0;
          nextButton.disabled = current === prepared.items.length - 1;
          counter.textContent = (current + 1) + " / " + prepared.items.length;
        }
        function moveStep(delta) {
          var nextIndex = current + delta;
          if (nextIndex < 0 || nextIndex >= prepared.items.length) return false;
          current = nextIndex;
          updateStep();
          return true;
        }
        previousButton.addEventListener("click", function () {
          moveStep(-1);
        });
        nextButton.addEventListener("click", function () {
          moveStep(1);
        });

        // The shared dispatcher targets the list inside the active section.
        registerActiveListActions(
          list,
          function () { return moveStep(-1); },
          function () { return moveStep(1); }
        );
        controls.appendChild(previousButton);
        controls.appendChild(counter);
        controls.appendChild(nextButton);
        updateStep();
      }
      return;
    }

    if (prepared.mode === "expand" && prepared.hasOverflow && controls) {
      var expanded = false;
      var toggle = root.document.createElement("button");
      toggle.type = "button";
      toggle.className = "atg-v4-content__expand";
      toggle.textContent = "Show more";
      toggle.setAttribute("aria-expanded", "false");
      draw(prepared.visibleCount);

      function setExpanded(nextExpanded) {
        if (expanded === nextExpanded) return false;
        expanded = nextExpanded;
        draw(expanded ? prepared.items.length : prepared.visibleCount);
        toggle.textContent = expanded ? "Show less" : "Show more";
        toggle.setAttribute("aria-expanded", expanded ? "true" : "false");
        return true;
      }

      toggle.addEventListener("click", function () {
        setExpanded(!expanded);
      });
      registerActiveListActions(
        function () { return setExpanded(false); },
        function () { return setExpanded(true); }
      );
      controls.appendChild(toggle);
      return;
    }

    draw(prepared.items.length);
  }

  function humanizeColumnName(name) {
    return String(name).split("_").map(function (part) {
      if (part.toLowerCase() === "id") return "ID";
      return part ? part.charAt(0).toUpperCase() + part.slice(1) : part;
    }).join(" ");
  }

  function renderTable(node, config, rawSource) {
    var rows = parseTable(
      rawSource,
      config.columns,
      config.row_separator || "\n|",
      config.column_separator || "~"
    );
    var presentation = config.presentation || {};
    rows = orderItems(rows, presentation.order || "original", config.columns);
    var columns = tableColumns(config.columns, presentation.show_columns);
    if (rows.length === 0) {
      node.setAttribute("hidden", "hidden");
      return;
    }
    var output = node.querySelector("[data-atg-v4-output]");
    if (!output) throw new Error("Content output slot is missing.");
    clear(output);
    var controls = node.querySelector("[data-atg-v4-controls]");
    if (controls) clear(controls);

    var table = root.document.createElement("table");
    table.className = "atg-v4-content__table";
    var head = root.document.createElement("thead");
    var headingRow = root.document.createElement("tr");
    columns.forEach(function (column) {
      var th = root.document.createElement("th");
      th.setAttribute("scope", "col");
      th.setAttribute("data-column", column.name);
      th.textContent = humanizeColumnName(column.name);
      headingRow.appendChild(th);
    });
    head.appendChild(headingRow);
    table.appendChild(head);
    var body = root.document.createElement("tbody");
    table.appendChild(body);
    rows.forEach(function (row) {
      var tr = root.document.createElement("tr");
      columns.forEach(function (column) {
        var td = root.document.createElement("td");
        td.setAttribute("data-column", column.name);
        td.textContent = String(row[column.name]);
        tr.appendChild(td);
      });
      body.appendChild(tr);
    });
    var label = node.querySelector(".atg-v4-content__label");
    table.setAttribute(
      "aria-label",
      label ? label.textContent : (config.field || "Table content")
    );
    output.appendChild(table);
  }

  function initializeNode(node) {
    if (node.getAttribute("data-atg-v4-initialized") === "true") return;
    node.setAttribute("data-atg-v4-initialized", "true");
    var config;
    try {
      config = JSON.parse(node.getAttribute("data-atg-v4-config") || "{}");
      if (config.shape === "list" || config.shape === "table") {
        var source = node.querySelector("[data-atg-v4-source]");
        if (!source) throw new Error("Content source carrier is missing.");
        var rawValue = source.innerHTML;
        if (config.shape === "list") renderList(node, config, rawValue);
        else renderTable(node, config, rawValue);
      }
    } catch (error) {
      node.setAttribute("data-atg-v4-error", "true");
      warn(
        "V4_CONTENT_RENDER_FAILED",
        error && error.message ? error.message : "Content could not be rendered.",
        { field: node.getAttribute("data-atg-v4-field") || "" }
      );
      var output = node.querySelector("[data-atg-v4-output]");
      if (output) clear(output);
      var controls = node.querySelector("[data-atg-v4-controls]");
      if (controls) clear(controls);
    }
  }

  function initialize(scope) {
    if (!scope || typeof scope.querySelectorAll !== "function") return;
    var nodes = [];
    if (scope.matches && scope.matches("[data-atg-v4-content]")) nodes.push(scope);
    Array.prototype.push.apply(
      nodes,
      scope.querySelectorAll("[data-atg-v4-content]")
    );
    nodes.forEach(initializeNode);
  }

  var api = root.AnkiTemplateV4Content = root.AnkiTemplateV4Content || {};
  api.splitList = splitList;
  api.splitTable = splitTable;
  api.parseTable = parseTable;
  api.orderItems = orderItems;
  api.preparePresentation = preparePresentation;
  api.tableColumns = tableColumns;
  api.humanizeColumnName = humanizeColumnName;
  api.initialize = initialize;
  api.initializeNode = initializeNode;

  if (root.document) {
    if (
      root.document.readyState === "loading" &&
      typeof root.document.addEventListener === "function"
    ) {
      root.document.addEventListener("DOMContentLoaded", function () {
        initialize(root.document);
      }, { once: true });
    } else {
      initialize(root.document);
    }
  }
}(typeof window !== "undefined" ? window : globalThis));
