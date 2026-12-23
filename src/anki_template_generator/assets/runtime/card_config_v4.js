(function (global) {
  "use strict";

  function report(code, message, field) {
    var api = global.AnkiTemplate;
    if (api && typeof api.reportDiagnostic === "function") {
      api.reportDiagnostic("warning", code, message, field ? { field: field } : undefined);
    } else if (global.console && typeof global.console.warn === "function") {
      global.console.warn("[ATG V4 CardConfig] " + code + ": " + message);
    }
  }

  function isObject(value) {
    return value !== null && typeof value === "object" && !Array.isArray(value);
  }

  function resolveOverride(descriptor, override, field) {
    if (!isObject(override)) {
      report(
        "CARD_CONFIG_FIELD_OVERRIDE_INVALID",
        "Override must be an object; template defaults are used.",
        field
      );
      return null;
    }

    var shape = descriptor.shape === "list" || typeof descriptor.separator === "string"
      ? "list"
      : descriptor.shape === "table" || Array.isArray(descriptor.columns)
        ? "table"
        : "scalar";
    var allowed = shape === "list"
      ? ["separator"]
      : shape === "table"
        ? ["row_separator", "column_separator"]
        : [];
    var keys = Object.keys(override);
    var unsupported = keys.filter(function (key) {
      return allowed.indexOf(key) < 0;
    });
    if (unsupported.length) {
      report(
        "CARD_CONFIG_OVERRIDE_UNSUPPORTED",
        "Unsupported " + shape + " override option(s): " + unsupported.join(", ") +
          "; template defaults are used.",
        field
      );
      return null;
    }

    var candidate = {};
    for (var index = 0; index < keys.length; index += 1) {
      var key = keys[index];
      var value = override[key];
      if (typeof value !== "string" || !value) {
        report(
          "CARD_CONFIG_SEPARATOR_INVALID",
          key + " must be a non-empty string; template defaults are used.",
          field
        );
        return null;
      }
      candidate[key] = value;
    }

    if (shape === "table") {
      var rowSeparator = Object.prototype.hasOwnProperty.call(candidate, "row_separator")
        ? candidate.row_separator
        : descriptor.row_separator || "\n|";
      var columnSeparator = Object.prototype.hasOwnProperty.call(candidate, "column_separator")
        ? candidate.column_separator
        : descriptor.column_separator || "~";
      if (
        rowSeparator.indexOf(columnSeparator) >= 0 ||
        columnSeparator.indexOf(rowSeparator) >= 0
      ) {
        report(
          "CARD_CONFIG_TABLE_SEPARATORS_OVERLAP",
          "Row and column separators must not contain one another; template defaults are used.",
          field
        );
        return null;
      }
    }

    return candidate;
  }

  function applyOverrides(value, fields) {
    if (Array.isArray(value)) {
      value.forEach(function (item) { applyOverrides(item, fields); });
      return;
    }
    if (!isObject(value)) return;

    if (typeof value.field === "string" && Object.prototype.hasOwnProperty.call(fields, value.field)) {
      var candidate = resolveOverride(value, fields[value.field], value.field);
      if (candidate) {
        Object.keys(candidate).forEach(function (key) {
          value[key] = candidate[key];
        });
      }
    }

    Object.keys(value).forEach(function (key) {
      applyOverrides(value[key], fields);
    });
  }

  function parseCardConfig(rawValue) {
    if (!rawValue || !String(rawValue).trim()) return null;

    var parsed;
    try {
      parsed = JSON.parse(String(rawValue));
    } catch (error) {
      report(
        "CARD_CONFIG_JSON_INVALID",
        "CardConfig is not valid JSON; template defaults are used."
      );
      return null;
    }
    if (!isObject(parsed)) {
      report(
        "CARD_CONFIG_ROOT_INVALID",
        "CardConfig JSON must contain an object; template defaults are used."
      );
      return null;
    }

    Object.keys(parsed).forEach(function (key) {
      if (key !== "fields" && key !== "components") {
        report(
          "CARD_CONFIG_ROOT_KEY_UNSUPPORTED",
          "Unsupported CardConfig root key " + JSON.stringify(key) + "; it is ignored."
        );
      }
    });

    var fields = parsed.fields === undefined ? {} : parsed.fields;
    if (!isObject(fields)) {
      report(
        "CARD_CONFIG_FIELDS_INVALID",
        "CardConfig 'fields' must be an object; all field overrides are ignored."
      );
      fields = {};
    }
    if (isObject(parsed.components) && Object.keys(parsed.components).length) {
      report(
        "CARD_CONFIG_COMPONENT_OVERRIDES_UNSUPPORTED",
        "Component-specific CardConfig overrides are not part of the current v4 contract; they are ignored."
      );
    } else if (parsed.components !== undefined && !isObject(parsed.components)) {
      report(
        "CARD_CONFIG_COMPONENTS_INVALID",
        "CardConfig 'components' must be an object; component overrides are ignored."
      );
    }
    return fields;
  }

  var CONFIG_ATTRIBUTES = [
    "data-atg-v4-config",
    "data-atg-v4-relation-config",
    "data-atg-v4-reorder-config",
    "data-atg-v4-answer-config",
    "data-atg-v4-reveal-config",
    "data-atg-v4-random-cloze-config"
  ];

  function apply(root) {
    if (!root || typeof root.querySelectorAll !== "function") return;

    var cards = root.matches && root.matches(".anki-component-card")
      ? [root]
      : Array.prototype.slice.call(root.querySelectorAll(".anki-component-card"));
    cards.forEach(function (card) {
      var carrier = card.querySelector("[data-atg-local-config]");
      if (!carrier) return;
      var fields = parseCardConfig(carrier.value);
      if (!fields || !Object.keys(fields).length) return;

      var selector = CONFIG_ATTRIBUTES.map(function (attribute) {
        return "[" + attribute + "]";
      }).join(",");
      var hosts = card.querySelectorAll(selector);
      Array.prototype.forEach.call(hosts, function (host) {
        for (var index = 0; index < CONFIG_ATTRIBUTES.length; index += 1) {
          var attribute = CONFIG_ATTRIBUTES[index];
          var serialized = host.getAttribute(attribute);
          if (!serialized) continue;
          try {
            var config = JSON.parse(serialized);
            applyOverrides(config, fields);
            host.setAttribute(attribute, JSON.stringify(config));
          } catch (error) {
            report(
              "CARD_CONFIG_HOST_CONFIG_INVALID",
              "A generated component configuration could not be updated; template defaults are used."
            );
          }
          break;
        }
      });
    });
  }

  global.AnkiTemplateV4CardConfig = { apply: apply };
})(window);
