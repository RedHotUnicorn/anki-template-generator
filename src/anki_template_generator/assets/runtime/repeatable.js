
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

  function splitFieldValue(value, separator) {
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

  function shuffleItems(items) {
    for (var index = items.length - 1; index > 0; index -= 1) {
      var target = Math.floor(Math.random() * (index + 1));
      var current = items[index];
      items[index] = items[target];
      items[target] = current;
    }
    return items;
  }

  function reportCollectionDiagnostic(level, code, message, context) {
    var api = window.AnkiTemplate;
    if (api && typeof api.reportDiagnostic === "function") {
      api.reportDiagnostic(level, code, message, context);
    } else if (String(level || "").toUpperCase() !== "INFO") {
      warn("Collection " + level + " [" + code + "]: " + message);
    }
  }

  function reportLocalConfigDiagnostic(code, message, context) {
    var api = window.AnkiTemplate;
    if (api && typeof api.reportDiagnostic === "function") {
      api.reportDiagnostic("WARNING", code, message, context);
    } else {
      warn("CardConfig [" + code + "]: " + message);
    }
  }

  function isPlainConfigObject(value) {
    return Boolean(value) && typeof value === "object" && !Array.isArray(value);
  }

  function hasOwn(value, key) {
    return Object.prototype.hasOwnProperty.call(value, key);
  }

  function localSelectionError(code, message, context) {
    return { valid: false, code: code, message: message, context: context || {} };
  }

  function mergeLocalSelection(base, overrides, componentType, container) {
    if (!isPlainConfigObject(overrides)) {
      return localSelectionError(
        "LOCAL_CONFIG_SELECTION_INVALID",
        "The selection override must be an object."
      );
    }
    var allowedKeys = componentType === "activity"
      ? ["mode", "count", "min_per_group", "shuffle_items", "shuffle_groups"]
      : ["mode", "count"];
    var unsupported = Object.keys(overrides).filter(function (key) {
      return allowedKeys.indexOf(key) === -1;
    });
    if (unsupported.length) {
      return localSelectionError(
        "LOCAL_CONFIG_SELECTION_OPTIONS_UNSUPPORTED",
        "Unsupported selection option(s): " + unsupported.join(", "),
        { options: unsupported }
      );
    }

    var selection = Object.assign({}, base || {});
    Object.keys(overrides).forEach(function (key) {
      selection[key] = overrides[key];
    });
    // Switching to 'all' makes an inherited count irrelevant; a new count
    // must not be supplied explicitly for that mode.
    if (overrides.mode === "all" && !hasOwn(overrides, "count")) {
      delete selection.count;
    }

    var modes = componentType === "activity"
      ? ["all", "random", "balanced"]
      : ["all", "random", "balanced", "all_correct"];
    if (modes.indexOf(selection.mode || "all") === -1) {
      return localSelectionError(
        "LOCAL_CONFIG_SELECTION_INVALID",
        "Unsupported selection mode for " + componentType + ".",
        { mode: selection.mode }
      );
    }
    selection.mode = selection.mode || "all";

    if (selection.mode === "all") {
      if (hasOwn(selection, "count")) {
        return localSelectionError(
          "LOCAL_CONFIG_SELECTION_INVALID",
          "Selection mode 'all' does not accept a count."
        );
      }
    } else if (!Number.isInteger(selection.count) || selection.count < 1) {
      return localSelectionError(
        "LOCAL_CONFIG_SELECTION_INVALID",
        "Selection modes other than 'all' require a positive integer count.",
        { count: selection.count }
      );
    }

    if (componentType === "activity") {
      if (selection.min_per_group === undefined) selection.min_per_group = 0;
      if (!Number.isInteger(selection.min_per_group) || selection.min_per_group < 0) {
        return localSelectionError(
          "LOCAL_CONFIG_SELECTION_INVALID",
          "min_per_group must be a non-negative integer."
        );
      }
      ["shuffle_items", "shuffle_groups"].forEach(function (key) {
        if (selection[key] === undefined) selection[key] = false;
      });
      if (typeof selection.shuffle_items !== "boolean" ||
          typeof selection.shuffle_groups !== "boolean") {
        return localSelectionError(
          "LOCAL_CONFIG_SELECTION_INVALID",
          "shuffle_items and shuffle_groups must be booleans."
        );
      }
    } else if (selection.mode === "balanced" || selection.mode === "all_correct") {
      var columns;
      try {
        columns = JSON.parse(container.getAttribute("data-column-schema") || "[]");
      } catch (error) {
        columns = [];
      }
      var booleanColumns = Array.isArray(columns) ? columns.filter(function (column) {
        return column && column.type === "boolean";
      }) : [];
      if (booleanColumns.length !== 1) {
        return localSelectionError(
          "LOCAL_CONFIG_SELECTION_INVALID",
          "The selected Collection mode requires exactly one boolean column."
        );
      }
    }
    return { valid: true, selection: selection };
  }

  function readCollectionSelection(container) {
    var selection = { mode: container.getAttribute("data-selection-mode") || "all" };
    var count = container.getAttribute("data-selection-count");
    if (count !== null && count !== "") selection.count = Number(count);
    return selection;
  }

  function applyCollectionOrderOverride(container, order, componentId, side) {
    var mode;
    var by = null;
    var direction = "asc";
    if (order === "random" || order === "original") {
      mode = order;
    } else if (isPlainConfigObject(order)) {
      var unsupported = Object.keys(order).filter(function (key) {
        return key !== "by" && key !== "direction";
      });
      var schema;
      try {
        schema = JSON.parse(container.getAttribute("data-column-schema") || "[]");
      } catch (error) {
        schema = [];
      }
      by = order.by;
      direction = order.direction === undefined ? "asc" : order.direction;
      if (unsupported.length ||
          typeof by !== "string" ||
          !Array.isArray(schema) ||
          !schema.some(function (column) { return column && column.name === by; }) ||
          ["asc", "desc"].indexOf(direction) === -1) {
        reportLocalConfigDiagnostic(
          "LOCAL_CONFIG_ORDER_INVALID",
          "The order override for component '" + componentId + "' is invalid; the template order is used.",
          { component: componentId, side: side }
        );
        return;
      }
      mode = "column";
    } else {
      reportLocalConfigDiagnostic(
        "LOCAL_CONFIG_ORDER_INVALID",
        "The order override for component '" + componentId + "' must be 'random', 'original', or a column sort object; the template order is used.",
        { component: componentId, side: side }
      );
      return;
    }

    container.setAttribute("data-order-mode", mode);
    if (mode === "column") {
      container.setAttribute("data-order-by", by);
      container.setAttribute("data-order-direction", direction);
    } else {
      container.removeAttribute("data-order-by");
      container.removeAttribute("data-order-direction");
    }
  }

  function applyCollectionComponentOverride(container, componentId, override, side) {
    if (!isPlainConfigObject(override)) {
      reportLocalConfigDiagnostic(
        "LOCAL_CONFIG_COMPONENT_INVALID",
        "The override for component '" + componentId + "' must be an object.",
        { component: componentId }
      );
      return;
    }
    var unsupported = Object.keys(override).filter(function (key) {
      return ["selection", "front", "back"].indexOf(key) === -1;
    });
    if (unsupported.length) {
      reportLocalConfigDiagnostic(
        "LOCAL_CONFIG_COMPONENT_OPTIONS_UNSUPPORTED",
        "Unsupported option(s) for Collection '" + componentId + "': " + unsupported.join(", "),
        { component: componentId, options: unsupported }
      );
    }
    if (hasOwn(override, "selection")) {
      var merged = mergeLocalSelection(
        readCollectionSelection(container), override.selection, "collection", container
      );
      if (!merged.valid) {
        reportLocalConfigDiagnostic(
          merged.code,
          "Collection '" + componentId + "': " + merged.message,
          { component: componentId, options: merged.context }
        );
      } else {
        container.setAttribute("data-selection-mode", merged.selection.mode);
        if (hasOwn(merged.selection, "count")) {
          container.setAttribute("data-selection-count", merged.selection.count);
        } else {
          container.removeAttribute("data-selection-count");
        }
      }
    }
    if (hasOwn(override, side)) {
      var sideOverride = override[side];
      if (!isPlainConfigObject(sideOverride)) {
        reportLocalConfigDiagnostic(
          "LOCAL_CONFIG_COMPONENT_SIDE_INVALID",
          "The '" + side + "' override for Collection '" + componentId + "' must be an object.",
          { component: componentId, side: side }
        );
        return;
      }
      var sideUnsupported = Object.keys(sideOverride).filter(function (key) {
        return key !== "order";
      });
      if (sideUnsupported.length) {
        reportLocalConfigDiagnostic(
          "LOCAL_CONFIG_COMPONENT_SIDE_OPTIONS_UNSUPPORTED",
          "Unsupported " + side + " option(s) for Collection '" + componentId + "': " +
            sideUnsupported.join(", "),
          { component: componentId, side: side, options: sideUnsupported }
        );
      }
      if (hasOwn(sideOverride, "order")) {
        applyCollectionOrderOverride(container, sideOverride.order, componentId, side);
      }
    }
  }

  function applyActivityComponentOverride(host, componentId, override) {
    if (!isPlainConfigObject(override)) {
      reportLocalConfigDiagnostic(
        "LOCAL_CONFIG_COMPONENT_INVALID",
        "The override for Activity '" + componentId + "' must be an object.",
        { component: componentId }
      );
      return;
    }
    var unsupported = Object.keys(override).filter(function (key) {
      return key !== "selection";
    });
    if (unsupported.length) {
      reportLocalConfigDiagnostic(
        "LOCAL_CONFIG_COMPONENT_OPTIONS_UNSUPPORTED",
        "Unsupported option(s) for Activity '" + componentId + "': " + unsupported.join(", "),
        { component: componentId, options: unsupported }
      );
    }
    if (!hasOwn(override, "selection")) return;

    var config;
    try {
      config = JSON.parse(host.getAttribute("data-atg-activity-config") || "{}");
    } catch (error) {
      config = null;
    }
    if (!isPlainConfigObject(config) || !isPlainConfigObject(config.selection)) {
      reportLocalConfigDiagnostic(
        "LOCAL_CONFIG_ACTIVITY_CONFIG_INVALID",
        "The embedded Activity configuration for '" + componentId + "' could not be updated.",
        { component: componentId }
      );
      return;
    }
    var merged = mergeLocalSelection(
      config.selection, override.selection, "activity", null
    );
    if (!merged.valid) {
      reportLocalConfigDiagnostic(
        merged.code,
        "Activity '" + componentId + "': " + merged.message,
        { component: componentId, options: merged.context }
      );
      return;
    }
    config.selection = merged.selection;
    host.setAttribute("data-atg-activity-config", JSON.stringify(config));
  }

  function currentCardSide(root) {
    if (root && typeof root.matches === "function") {
      if (root.matches(".anki-component-card--back")) return "back";
      if (root.matches(".anki-component-card--front")) return "front";
    }
    if (root && typeof root.querySelector === "function") {
      if (root.querySelector(".anki-component-card--back")) return "back";
      if (root.querySelector(".anki-component-card--front")) return "front";
    }
    return "front";
  }

  function applyLocalComponentConfig(root, componentConfig, side) {
    if (!isPlainConfigObject(componentConfig)) {
      reportLocalConfigDiagnostic(
        "LOCAL_CONFIG_COMPONENTS_INVALID",
        "CardConfig 'components' must be an object keyed by component id."
      );
      return;
    }

    var collections = Array.prototype.slice.call(
      root.querySelectorAll("[data-anki-collection]")
    );
    var activities = []
      .concat(Array.prototype.slice.call(root.querySelectorAll("[data-atg-categorize]")))
      .concat(Array.prototype.slice.call(root.querySelectorAll("[data-atg-categorize-reveal]")));

    Object.keys(componentConfig).forEach(function (componentId) {
      var matchingCollections = collections.filter(function (container) {
        return container.getAttribute("data-collection-id") === componentId;
      });
      var matchingActivities = activities.filter(function (host) {
        try {
          var config = JSON.parse(host.getAttribute("data-atg-activity-config") || "{}");
          return config.id === componentId;
        } catch (error) {
          return false;
        }
      });
      if (matchingCollections.length && matchingActivities.length) {
        reportLocalConfigDiagnostic(
          "LOCAL_CONFIG_COMPONENT_ID_AMBIGUOUS",
          "Component id '" + componentId + "' is used by both a Collection and an Activity; its override is ignored.",
          { component: componentId }
        );
        return;
      }
      if (matchingCollections.length) {
        matchingCollections.forEach(function (container) {
          applyCollectionComponentOverride(
            container, componentId, componentConfig[componentId], side
          );
        });
      } else if (matchingActivities.length) {
        matchingActivities.forEach(function (host) {
          applyActivityComponentOverride(host, componentId, componentConfig[componentId]);
        });
      }
      // A component may exist only on the other card side, so absence here is
      // not an error and must not generate a false diagnostic.
    });
  }

  function applyLocalCardConfig(root) {
    if (!root || typeof root.querySelector !== "function") return;
    var configElement = root.querySelector("[data-atg-local-config]");
    if (!configElement) return;

    var rawConfig = typeof configElement.value === "string"
      ? configElement.value
      : configElement.textContent || "";
    if (!rawConfig.trim()) return;

    var localConfig;
    try {
      localConfig = JSON.parse(rawConfig);
    } catch (error) {
      reportLocalConfigDiagnostic(
        "LOCAL_CONFIG_JSON_INVALID",
        "CardConfig is not valid JSON; template defaults are being used.",
        { error: error && error.message ? error.message : String(error) }
      );
      return;
    }
    if (!isPlainConfigObject(localConfig) ||
        Object.keys(localConfig).some(function (key) {
          return key !== "fields" && key !== "components";
        }) ||
        (localConfig.fields !== undefined && !isPlainConfigObject(localConfig.fields)) ||
        (localConfig.components !== undefined && !isPlainConfigObject(localConfig.components))) {
      reportLocalConfigDiagnostic(
        "LOCAL_CONFIG_SHAPE_INVALID",
        "CardConfig must contain optional 'fields' and/or 'components' objects; template defaults are being used."
      );
      return;
    }
    localConfig.fields = localConfig.fields || {};
    localConfig.components = localConfig.components || {};

    var seenFields = Object.create(null);
    root.querySelectorAll("[data-atg-field]").forEach(function (component) {
      var fieldName = component.getAttribute("data-atg-field");
      var componentType = component.getAttribute("data-atg-component-type");
      if (!fieldName || !componentType ||
          !Object.prototype.hasOwnProperty.call(localConfig.fields, fieldName)) {
        return;
      }
      seenFields[fieldName] = true;
      var fieldOverrides = localConfig.fields[fieldName];
      if (!isPlainConfigObject(fieldOverrides)) {
        reportLocalConfigDiagnostic(
          "LOCAL_CONFIG_FIELD_INVALID",
          "The override for field '" + fieldName + "' must be an object; template defaults are being used.",
          { field: fieldName }
        );
        return;
      }

      var allowedKeys = ["show_label"];
      var list = component.querySelector("[data-anki-list]");
      var collection = list && list.getAttribute("data-anki-collection") !== null;
      if (componentType === "term") allowedKeys.push("font_size");
      if (list) {
        if (collection) allowedKeys.push("row_separator", "column_separator");
        else allowedKeys.push("separator");
      }
      var unsupported = Object.keys(fieldOverrides).filter(function (key) {
        return allowedKeys.indexOf(key) === -1;
      });
      if (unsupported.length) {
        reportLocalConfigDiagnostic(
          "LOCAL_CONFIG_OPTIONS_UNSUPPORTED",
          "Unsupported CardConfig option(s) for field '" + fieldName + "': " +
            unsupported.join(", ") + "; template defaults are being used.",
          { field: fieldName, options: unsupported }
        );
      }

      if (Object.prototype.hasOwnProperty.call(fieldOverrides, "show_label")) {
        if (typeof fieldOverrides.show_label !== "boolean") {
          reportLocalConfigDiagnostic(
            "LOCAL_CONFIG_SHOW_LABEL_INVALID",
            "The show_label override for field '" + fieldName + "' must be a boolean.",
            { field: fieldName }
          );
        } else {
          component.setAttribute("data-atg-show-label", String(fieldOverrides.show_label));
        }
      }

      if (Object.prototype.hasOwnProperty.call(fieldOverrides, "font_size")) {
        if (componentType !== "term") {
          // The unsupported-option diagnostic above explains this component/option pair.
        } else if (["small", "medium", "large", "xlarge"].indexOf(fieldOverrides.font_size) === -1) {
          reportLocalConfigDiagnostic(
            "LOCAL_CONFIG_FONT_SIZE_INVALID",
            "font_size for field '" + fieldName + "' must be small, medium, large, or xlarge.",
            { field: fieldName }
          );
        } else {
          component.setAttribute("data-atg-font-size", fieldOverrides.font_size);
        }
      }
    });

    root.querySelectorAll("[data-anki-list]").forEach(function (container) {
      var fieldName = container.getAttribute("data-anki-field");
      if (!fieldName || !Object.prototype.hasOwnProperty.call(localConfig.fields, fieldName)) {
        return;
      }
      seenFields[fieldName] = true;
      var fieldOverrides = localConfig.fields[fieldName];
      if (!isPlainConfigObject(fieldOverrides)) return;

      var isCollection = container.getAttribute("data-anki-collection") !== null;
      var separatorKeys = isCollection
        ? ["row_separator", "column_separator"]
        : ["separator"];
      var allowedKeys = separatorKeys.concat(["show_label"]);
      var unsupported = Object.keys(fieldOverrides).filter(function (key) {
        return allowedKeys.indexOf(key) === -1;
      });
      if (unsupported.length) {
        reportLocalConfigDiagnostic(
          "LOCAL_CONFIG_OPTIONS_UNSUPPORTED",
          "Unsupported CardConfig option(s) for field '" + fieldName + "': " +
            unsupported.join(", ") + "; template defaults are being used.",
          { field: fieldName, options: unsupported }
        );
        return;
      }

      var requestedSeparators = Object.keys(fieldOverrides).filter(function (key) {
        return separatorKeys.indexOf(key) !== -1;
      });
      if (!requestedSeparators.length) return;

      var invalid = requestedSeparators.filter(function (key) {
        return typeof fieldOverrides[key] !== "string" || fieldOverrides[key] === "";
      });
      if (invalid.length) {
        reportLocalConfigDiagnostic(
          "LOCAL_CONFIG_SEPARATOR_INVALID",
          "Separator overrides for field '" + fieldName + "' must be non-empty strings; template defaults are being used.",
          { field: fieldName, options: invalid }
        );
        return;
      }

      if (isCollection) {
        var rowSeparator = Object.prototype.hasOwnProperty.call(fieldOverrides, "row_separator")
          ? fieldOverrides.row_separator
          : container.getAttribute("data-row-separator");
        var columnSeparator = Object.prototype.hasOwnProperty.call(fieldOverrides, "column_separator")
          ? fieldOverrides.column_separator
          : container.getAttribute("data-column-separator");
        if (
          typeof rowSeparator !== "string" ||
          typeof columnSeparator !== "string" ||
          !rowSeparator ||
          !columnSeparator ||
          rowSeparator.indexOf(columnSeparator) !== -1 ||
          columnSeparator.indexOf(rowSeparator) !== -1
        ) {
          reportLocalConfigDiagnostic(
            "LOCAL_CONFIG_TABLE_SEPARATORS_INVALID",
            "The row and column separators for field '" + fieldName + "' must be non-empty and must not contain each other; template defaults are being used.",
            { field: fieldName }
          );
          return;
        }
        if (Object.prototype.hasOwnProperty.call(fieldOverrides, "row_separator")) {
          container.setAttribute("data-row-separator", rowSeparator);
        }
        if (Object.prototype.hasOwnProperty.call(fieldOverrides, "column_separator")) {
          container.setAttribute("data-column-separator", columnSeparator);
        }
      } else if (Object.prototype.hasOwnProperty.call(fieldOverrides, "separator")) {
        container.setAttribute("data-separator", fieldOverrides.separator);
      }
    });

    Object.keys(localConfig.fields).forEach(function (fieldName) {
      if (!seenFields[fieldName]) {
        reportLocalConfigDiagnostic(
          "LOCAL_CONFIG_FIELD_NOT_FOUND",
          "CardConfig references field '" + fieldName + "', which is not used by this card side.",
          { field: fieldName }
        );
      }
    });

    if (Object.keys(localConfig.components).length) {
      applyLocalComponentConfig(root, localConfig.components, currentCardSide(root));
    }
  }

  function splitStructuredTable(input, rowSeparator, columnSeparator) {
    var source = String(input).replace(/\r\n?/g, "\n").replace(/\n{2,}/g, "\n").trim();
    var firstRowMarker = rowSeparator.slice(rowSeparator.lastIndexOf("\n") + 1);
    if (firstRowMarker && source.indexOf(firstRowMarker) === 0) {
      source = source.slice(firstRowMarker.length);
    }
    var rows = [];
    var currentRow = [];
    var currentCell = "";
    var index = 0;
    while (index < source.length) {
      if (source.charAt(index) === "\\") {
        if (source.charAt(index + 1) === "\\") {
          currentCell += "\\";
          index += 2;
        } else if (source.slice(index + 1, index + 1 + rowSeparator.length) === rowSeparator) {
          currentCell += rowSeparator;
          index += rowSeparator.length + 1;
        } else if (source.slice(index + 1, index + 1 + columnSeparator.length) === columnSeparator) {
          currentCell += columnSeparator;
          index += columnSeparator.length + 1;
        } else {
          currentCell += "\\";
          index += 1;
        }
      } else if (source.slice(index, index + rowSeparator.length) === rowSeparator) {
        currentRow.push(currentCell.trim());
        if (currentRow.some(function (cell) { return cell !== ""; })) rows.push(currentRow);
        currentRow = [];
        currentCell = "";
        index += rowSeparator.length;
      } else if (source.slice(index, index + columnSeparator.length) === columnSeparator) {
        currentRow.push(currentCell.trim());
        currentCell = "";
        index += columnSeparator.length;
      } else {
        currentCell += source.charAt(index);
        index += 1;
      }
    }
    currentRow.push(currentCell.trim());
    if (currentRow.some(function (cell) { return cell !== ""; })) rows.push(currentRow);
    return rows;
  }

  function safeCollectionStorageRead(key) {
    try {
      var storage = window.localStorage;
      if (!storage || typeof storage.getItem !== "function") return { available: false, value: null };
      return { available: true, value: storage.getItem(key) };
    } catch (error) {
      return { available: false, value: null };
    }
  }

  function safeCollectionStorageWrite(key, value) {
    try {
      var storage = window.localStorage;
      if (!storage || typeof storage.setItem !== "function") return false;
      storage.setItem(key, value);
      return true;
    } catch (error) {
      return false;
    }
  }

  function pickCollectionRows(rows, count, randomize) {
    var candidates = rows.slice();
    if (randomize) shuffleItems(candidates);
    return candidates.slice(0, Math.min(count, candidates.length));
  }

  function selectCollectionRows(rows, mode, count, randomize, booleanColumn) {
    if (mode === "all" || count === null) return rows.slice();
    var targetCount = Math.min(count, rows.length);
    if (mode === "random") {
      return pickCollectionRows(rows, targetCount, randomize);
    }
    var correctRows = rows.filter(function (row) { return row.values[booleanColumn] === true; });
    var incorrectRows = rows.filter(function (row) { return row.values[booleanColumn] === false; });
    if (mode === "all_correct") {
      if (correctRows.length > targetCount) {
        reportCollectionDiagnostic(
          "WARNING",
          "COLLECTION_CORRECT_COUNT_EXCEEDS_LIMIT",
          "The number of correct rows exceeds the requested selection count; all correct rows are shown.",
          { correct: correctRows.length, requested: targetCount }
        );
        return correctRows.slice();
      }
      return correctRows.concat(
        pickCollectionRows(incorrectRows, targetCount - correctRows.length, randomize)
      );
    }
    if (mode === "balanced") {
      var correctTarget = Math.floor(targetCount / 2);
      if (targetCount % 2 === 1 && randomize && Math.random() < 0.5) {
        correctTarget += 1;
      }
      var incorrectTarget = targetCount - correctTarget;
      var selected = pickCollectionRows(correctRows, correctTarget, randomize)
        .concat(pickCollectionRows(incorrectRows, incorrectTarget, randomize));
      if (selected.length < targetCount) {
        var selectedIndexes = Object.create(null);
        selected.forEach(function (row) { selectedIndexes[row.originalIndex] = true; });
        var remaining = rows.filter(function (row) {
          return !selectedIndexes[row.originalIndex];
        });
        selected = selected.concat(
          pickCollectionRows(remaining, targetCount - selected.length, randomize)
        );
      }
      return selected;
    }
    reportCollectionDiagnostic(
      "WARNING",
      "COLLECTION_UNKNOWN_SELECTION_MODE",
      "Unknown selection mode; showing all valid rows.",
      { mode: mode }
    );
    return rows.slice();
  }

  function orderCollectionRows(rows, container, schema) {
    var mode = container.getAttribute("data-order-mode") || "random";
    if (mode === "random") return shuffleItems(rows.slice());
    if (mode === "original") {
      return rows.slice().sort(function (left, right) {
        return left.originalIndex - right.originalIndex;
      });
    }
    if (mode === "column") {
      var columnName = container.getAttribute("data-order-by");
      var direction = container.getAttribute("data-order-direction") || "asc";
      var column = schema.filter(function (item) { return item.name === columnName; })[0];
      if (!column) {
        reportCollectionDiagnostic(
          "ERROR",
          "COLLECTION_UNKNOWN_SORT_COLUMN",
          "The configured sort column does not exist; original order is used.",
          { column: columnName }
        );
        return rows.slice().sort(function (left, right) {
          return left.originalIndex - right.originalIndex;
        });
      }
      var sign = direction === "desc" ? -1 : 1;
      return rows.slice().sort(function (left, right) {
        var a = left.values[columnName];
        var b = right.values[columnName];
        var comparison = 0;
        if (column.type === "number") comparison = a - b;
        else if (column.type === "boolean") comparison = Number(a) - Number(b);
        else comparison = String(a).localeCompare(String(b));
        return comparison === 0
          ? left.originalIndex - right.originalIndex
          : comparison * sign;
      });
    }
    reportCollectionDiagnostic(
      "WARNING",
      "COLLECTION_UNKNOWN_ORDER_MODE",
      "Unknown order mode; original order is used.",
      { mode: mode }
    );
    return rows.slice().sort(function (left, right) {
      return left.originalIndex - right.originalIndex;
    });
  }

  function collectionRowsSignature(rows, schema) {
    var source = JSON.stringify({
      columns: schema,
      rows: rows.map(function (row) {
        return { index: row.originalIndex, values: row.rawValues };
      })
    });
    var hash = 2166136261;
    for (var index = 0; index < source.length; index += 1) {
      hash ^= source.charCodeAt(index);
      hash = Math.imul(hash, 16777619);
    }
    return (hash >>> 0).toString(16);
  }

  function prepareStructuredCollection(container) {
    var fieldName = container.getAttribute("data-anki-field") || "";
    var schema;
    var visibleColumns;
    try {
      schema = JSON.parse(container.getAttribute("data-column-schema") || "[]");
      if (!Array.isArray(schema) || !schema.length) throw new Error("Column schema is empty.");
    } catch (error) {
      reportCollectionDiagnostic(
        "ERROR",
        "COLLECTION_SCHEMA_INVALID",
        error && error.message ? error.message : "The column schema could not be read.",
        { field: fieldName }
      );
      return { rows: [], schema: [], visibleColumns: [] };
    }
    try {
      visibleColumns = JSON.parse(
        container.getAttribute("data-show-columns") || "null"
      );
      if (!Array.isArray(visibleColumns) || !visibleColumns.length) {
        visibleColumns = schema.map(function (column) { return column.name; });
      }
    } catch (error) {
      visibleColumns = schema.map(function (column) { return column.name; });
      reportCollectionDiagnostic(
        "WARNING",
        "COLLECTION_VISIBLE_COLUMNS_INVALID",
        "The visible column list could not be read; all columns are shown.",
        { field: fieldName }
      );
    }

    var sourceNode = container.querySelector("[data-anki-collection-source]");
    if (!sourceNode) {
      reportCollectionDiagnostic(
        "ERROR",
        "COLLECTION_SOURCE_MISSING",
        "The structured field source is missing; the collection is left empty.",
        { field: fieldName }
      );
      return { rows: [], schema: schema, visibleColumns: visibleColumns };
    }
    var source = typeof sourceNode.innerText === "string" && sourceNode.innerText !== ""
      ? sourceNode.innerText
      : sourceNode.textContent || "";
    var rowSeparator = container.getAttribute("data-row-separator") || "\n|";
    var columnSeparator = container.getAttribute("data-column-separator") || "~";
    var rawRows = splitStructuredTable(source, rowSeparator, columnSeparator);
    var rows = [];
    rawRows.forEach(function (cells, rowIndex) {
      if (cells.length !== schema.length) {
        reportCollectionDiagnostic(
          "WARNING",
          "COLLECTION_ROW_COLUMN_COUNT",
          "A row was skipped because its column count does not match the schema.",
          { field: fieldName, row: rowIndex + 1, expected: schema.length, actual: cells.length }
        );
        return;
      }
      var values = Object.create(null);
      var rawValues = Object.create(null);
      var valid = true;
      schema.forEach(function (column, columnIndex) {
        var rawValue = cells[columnIndex];
        rawValues[column.name] = rawValue;
        if (column.type === "boolean") {
          var normalizedBoolean = rawValue.toLowerCase();
          if (normalizedBoolean !== "true" && normalizedBoolean !== "false") {
            valid = false;
          } else {
            values[column.name] = normalizedBoolean === "true";
          }
        } else if (column.type === "number") {
          var numberValue = Number(rawValue);
          if (rawValue === "" || !isFinite(numberValue)) valid = false;
          else values[column.name] = numberValue;
        } else {
          values[column.name] = rawValue;
        }
      });
      if (!valid) {
        reportCollectionDiagnostic(
          "WARNING",
          "COLLECTION_ROW_VALUE_INVALID",
          "A row was skipped because one or more values do not match their column types.",
          { field: fieldName, row: rowIndex + 1 }
        );
        return;
      }
      rows.push({
        originalIndex: rowIndex + 1,
        values: values,
        rawValues: rawValues
      });
    });

    if (source.trim() && !rows.length) {
      reportCollectionDiagnostic(
        "ERROR",
        "COLLECTION_NO_VALID_ROWS",
        "The field contains data, but no rows match the configured table schema.",
        { field: fieldName }
      );
      return { rows: [], schema: schema, visibleColumns: visibleColumns };
    }

    var selectionMode = container.getAttribute("data-selection-mode") || "all";
    var selectionCountText = container.getAttribute("data-selection-count");
    var selectionCount = selectionCountText === null ? null : Number(selectionCountText);
    if (selectionCount !== null && rows.length < selectionCount) {
      reportCollectionDiagnostic(
        "WARNING",
        "COLLECTION_SELECTION_COUNT_EXCEEDS_ROWS",
        "Fewer valid rows are available than the requested selection count.",
        { field: fieldName, requested: selectionCount, available: rows.length }
      );
    }
    var selectionId = container.getAttribute("data-collection-id") || fieldName;
    var storageKey = "atg:collection:" + selectionId + ":selection";
    var sourceSignature = collectionRowsSignature(rows, schema);
    var root = typeof container.closest === "function"
      ? container.closest(".anki-component-card--back") ||
        container.closest(".anki-component-card--front")
      : null;
    var isBack = Boolean(root && String(root.className || "").indexOf("anki-component-card--back") !== -1);
    var booleanColumns = schema.filter(function (column) { return column.type === "boolean"; });
    var booleanColumn = booleanColumns.length === 1 ? booleanColumns[0].name : null;
    var selectedRows = null;

    if (selectionMode === "all") {
      selectedRows = rows.slice();
    } else if (isBack) {
      var savedState = safeCollectionStorageRead(storageKey);
      if (savedState.available && savedState.value !== null) {
        try {
          var savedSelection = JSON.parse(savedState.value);
          if (!savedSelection || !Array.isArray(savedSelection.indexes)) {
            throw new Error("Saved selection is not a valid selection object.");
          }
          if (savedSelection.signature !== sourceSignature) {
            throw new Error("Saved selection belongs to different collection data.");
          }
          var savedIndexes = savedSelection.indexes;
          var rowsByIndex = Object.create(null);
          rows.forEach(function (row) { rowsByIndex[row.originalIndex] = row; });
          var restored = savedIndexes.map(function (index) {
            return rowsByIndex[index];
          });
          if (restored.some(function (row) { return !row; })) {
            throw new Error("Saved selection no longer matches the current field rows.");
          }
          selectedRows = restored;
          reportCollectionDiagnostic(
            "INFO",
            "COLLECTION_SELECTION_RESTORED",
            "The same row selection used on Front was restored on Back.",
            { field: fieldName, selected: selectedRows.length }
          );
        } catch (error) {
          reportCollectionDiagnostic(
            "WARNING",
            "COLLECTION_SELECTION_RESTORE_FAILED",
            "The saved selection could not be restored; a deterministic fallback is used.",
            { field: fieldName, reason: error && error.message ? error.message : "invalid state" }
          );
        }
      } else {
        reportCollectionDiagnostic(
          "WARNING",
          "COLLECTION_SELECTION_STATE_MISSING",
          "No Front-side selection state was available; a deterministic fallback is used.",
          { field: fieldName }
        );
      }
      if (!selectedRows) {
        selectedRows = selectCollectionRows(
          rows, selectionMode, selectionCount, false, booleanColumn
        );
      }
    } else {
      selectedRows = selectCollectionRows(
        rows, selectionMode, selectionCount, true, booleanColumn
      );
      var serialized = JSON.stringify({
        signature: sourceSignature,
        indexes: selectedRows.map(function (row) { return row.originalIndex; })
      });
      if (!safeCollectionStorageWrite(storageKey, serialized)) {
        selectedRows = selectCollectionRows(
          rows, selectionMode, selectionCount, false, booleanColumn
        );
        reportCollectionDiagnostic(
          "WARNING",
          "COLLECTION_SELECTION_STORAGE_UNAVAILABLE",
          "Random selection is unavailable because the Front/Back state could not be saved; a deterministic selection is used.",
          { field: fieldName }
        );
      } else {
        reportCollectionDiagnostic(
          "INFO",
          "COLLECTION_SELECTION_SAVED",
          "The selected row indexes were saved for Back.",
          { field: fieldName, selected: selectedRows.length, total: rows.length }
        );
      }
    }

    selectedRows = orderCollectionRows(selectedRows, container, schema);
    reportCollectionDiagnostic(
      "INFO",
      "COLLECTION_PARSED",
      "The structured field was parsed.",
      { field: fieldName, total: rows.length, selected: selectedRows.length }
    );
    return { rows: selectedRows, schema: schema, visibleColumns: visibleColumns };
  }

  function appendCollectionCells(item, row, schema, visibleColumns) {
    visibleColumns.forEach(function (columnName) {
      var column = schema.filter(function (candidate) {
        return candidate.name === columnName;
      })[0];
      if (!column) return;
      var cell = document.createElement("span");
      var className = "anki-collection__cell anki-collection__cell--" + column.type;
      var value = row.values[columnName];
      if (column.type === "boolean") {
        className += value ? " anki-collection__cell--true" : " anki-collection__cell--false";
        cell.textContent = value ? "+" : "−";
        cell.setAttribute("aria-label", value ? "Correct" : "Incorrect");
      } else {
        cell.textContent = row.rawValues[columnName];
      }
      cell.className = className;
      cell.setAttribute("data-column", columnName);
      item.appendChild(cell);
    });
  }

  function warn(message) {
    if (window.console && typeof window.console.warn === "function") {
      window.console.warn(message);
    }
  }

  function getListControlHost(container, createIfMissing) {
    var component = container.parentNode;
    while (component && !(component.matches && component.matches(".anki-component"))) {
      component = component.parentNode;
    }
    var heading = component && component.querySelector
      ? component.querySelector(".anki-component__heading") ||
        component.querySelector(".anki-component__title-row")
      : null;
    var controls = heading && heading.querySelector
      ? heading.querySelector("[data-atg-list-controls]")
      : null;
    if (!controls) controls = container.querySelector("[data-atg-list-controls]");
    if (!controls && createIfMissing) {
      controls = document.createElement("div");
      controls.className = "anki-field-list__controls";
      controls.setAttribute("data-atg-list-controls", "");
      if (heading) heading.appendChild(controls);
      else container.appendChild(controls);
    }
    if (controls && heading && controls.parentNode === heading) {
      heading.setAttribute("data-atg-list-navigation", "");
    }
    return controls;
  }

  function renderFieldLists(root) {
    applyLocalCardConfig(root);
    root.querySelectorAll("[data-anki-list]").forEach(function (container) {
      if (container.getAttribute("data-anki-list-processed") !== "true") {
        var isCollection = container.getAttribute("data-anki-collection") !== null;
        var collectionData = isCollection ? prepareStructuredCollection(container) : null;
        var separator = container.getAttribute("data-separator");
        if (separator === null) separator = "|";
        if (separator === "") warn("Empty data-separator treats the field as one item.");
        var items = isCollection
          ? collectionData.rows
          : splitFieldValue(container.innerHTML, separator);
        var order = container.getAttribute("data-order");
        if (!isCollection && order === "random") {
          shuffleItems(items);
        } else if (!isCollection && order !== null && order !== "original") {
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
          if (isCollection) {
            appendCollectionCells(
              item,
              items[index],
              collectionData.schema,
              collectionData.visibleColumns
            );
          } else {
            item.innerHTML = items[index];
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
          var controls = getListControlHost(container, true);
          controls.classList.add("anki-field-list__controls--expand");
          controls.appendChild(button);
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
          var controls = getListControlHost(container, true);
          controls.appendChild(navigation);
        }
        container.setAttribute("data-anki-list-processed", "true");
      }

      var controlHost = getListControlHost(container, false);
      var toggle = controlHost
        ? controlHost.querySelector("[data-anki-list-toggle]")
        : container.querySelector("[data-anki-list-toggle]");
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

      navigation = navigation || (controlHost
        ? controlHost.querySelector("[data-anki-list-step-navigation]")
        : container.querySelector("[data-anki-list-step-navigation]"));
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
