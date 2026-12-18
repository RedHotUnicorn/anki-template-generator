/* Activity data parsing and validation. This module is intentionally UI-independent. */
(function (root) {
  "use strict";

  function splitTable(input, rowSeparator, columnSeparator, expectedColumns) {
    var source = String(input == null ? "" : input).replace(/\r\n?/g, "\n").replace(/\n[ \t]*\n+/g, "\n");
    var marker = rowSeparator.slice(rowSeparator.lastIndexOf("\n") + 1);
    var rows = [];
    var row = [];
    var cell = "";
    var index = 0;
    if (marker && source.trimStart().indexOf(marker) === 0) {
      source = source.trimStart().slice(marker.length);
    }
    while (index < source.length) {
      if (source.charAt(index) === "\\") {
        if (source.charAt(index + 1) === "\\") {
          cell += "\\";
          index += 2;
        } else if (source.slice(index + 1, index + 1 + rowSeparator.length) === rowSeparator) {
          cell += rowSeparator;
          index += rowSeparator.length + 1;
        } else if (columnSeparator &&
                   source.slice(index + 1, index + 1 + columnSeparator.length) === columnSeparator) {
          cell += columnSeparator;
          index += columnSeparator.length + 1;
        } else {
          cell += "\\";
          index += 1;
        }
      } else if (source.slice(index, index + rowSeparator.length) === rowSeparator) {
        row.push(cell.trim());
        if (row.some(function (value) { return value !== ""; })) rows.push(row);
        row = [];
        cell = "";
        index += rowSeparator.length;
      } else if (columnSeparator &&
                 source.slice(index, index + columnSeparator.length) === columnSeparator) {
        row.push(cell.trim());
        cell = "";
        index += columnSeparator.length;
      } else {
        cell += source.charAt(index);
        index += 1;
      }
    }
    row.push(cell.trim());
    if (row.some(function (value) { return value !== ""; })) rows.push(row);
    return rows;
  }

  function fail(errors, field, row, code, message) {
    errors.push({ field: field, row: row, code: code, message: message });
  }

  function uniqueIdMap(raw, field, options, errors) {
    var result = Object.create(null);
    var rows = splitTable(raw, options.rowSeparator, options.columnSeparator, 2);
    rows.forEach(function (cells, index) {
      var rowNumber = index + 1;
      if (cells.length !== 2 || !cells[0] || !cells[1]) {
        fail(errors, field, rowNumber, "DIMENSION_ROW_INVALID",
          "Each dimension row must contain a non-empty ID and display value.");
        return;
      }
      var id = cells[0];
      var display = cells[1];
      if (Object.prototype.hasOwnProperty.call(result, id)) {
        if (result[id] !== display) {
          fail(errors, field, rowNumber, "DIMENSION_ID_CONFLICT",
            "The same ID has conflicting display values.");
        }
        return;
      }
      result[id] = display;
    });
    return result;
  }

  function parseDistractors(raw, field, options, errors) {
    var rows = splitTable(raw, options.rowSeparator, "", 1);
    var seen = Object.create(null);
    var result = [];
    rows.forEach(function (cells, index) {
      var value = cells[0] || "";
      if (cells.length !== 1 || !value) {
        fail(errors, field, index + 1, "DISTRACTOR_ROW_INVALID",
          "Each distractor row must contain exactly one non-empty value.");
        return;
      }
      if (!Object.prototype.hasOwnProperty.call(seen, value)) {
        seen[value] = true;
        result.push(value);
      }
    });
    return result;
  }

  function parseActivityData(input) {
    var config = input || {};
    var options = {
      rowSeparator: config.rowSeparator || "\n|",
      columnSeparator: config.columnSeparator || "~"
    };
    var errors = [];
    var factsField = config.factsField || "facts";
    var sourceField = config.sourceDimensionField || null;
    var targetField = config.targetDimensionField || null;
    var sourceDistractorsField = config.sourceDistractorsField || null;
    var targetDistractorsField = config.targetDistractorsField || null;

    if (typeof config.facts !== "string" || !config.facts.trim()) {
      fail(errors, factsField, 0, "FACTS_REQUIRED", "The facts field is required and must not be empty.");
    }

    var sourceMap = sourceField
      ? uniqueIdMap(config.sourceDimension, sourceField, options, errors) : null;
    var targetMap = targetField
      ? uniqueIdMap(config.targetDimension, targetField, options, errors) : null;
    var sourceDistractorIds = sourceDistractorsField
      ? parseDistractors(config.sourceDistractors, sourceDistractorsField, options, errors) : [];
    var targetDistractorIds = targetDistractorsField
      ? parseDistractors(config.targetDistractors, targetDistractorsField, options, errors) : [];

    var facts = splitTable(config.facts, options.rowSeparator, options.columnSeparator, 2);
    var relations = [];
    var relationSeen = Object.create(null);
    var sourceObjects = Object.create(null);
    var targetObjects = Object.create(null);

    facts.forEach(function (cells, index) {
      var rowNumber = index + 1;
      if (cells.length !== 2 || !cells[0] || !cells[1]) {
        fail(errors, factsField, rowNumber, "FACT_ROW_INVALID",
          "Each fact row must contain exactly one non-empty Source ID and Target ID.");
        return;
      }
      var sourceId = cells[0];
      var targetId = cells[1];
      if (sourceMap && !Object.prototype.hasOwnProperty.call(sourceMap, sourceId)) {
        fail(errors, sourceField, rowNumber, "SOURCE_ID_UNRESOLVED",
          "Source ID '" + sourceId + "' is missing from its dimension.");
        return;
      }
      if (targetMap && !Object.prototype.hasOwnProperty.call(targetMap, targetId)) {
        fail(errors, targetField, rowNumber, "TARGET_ID_UNRESOLVED",
          "Target ID '" + targetId + "' is missing from its dimension.");
        return;
      }
      var relationKey = JSON.stringify([sourceId, targetId]);
      if (!Object.prototype.hasOwnProperty.call(relationSeen, relationKey)) {
        relationSeen[relationKey] = true;
        relations.push({ sourceId: sourceId, targetId: targetId });
      }
      sourceObjects[sourceId] = sourceMap ? sourceMap[sourceId] : sourceId;
      targetObjects[targetId] = targetMap ? targetMap[targetId] : targetId;
    });

    function resolveDistractors(ids, map, field, objects) {
      return ids.reduce(function (result, id, index) {
        if (map && !Object.prototype.hasOwnProperty.call(map, id)) {
          fail(errors, field, index + 1, "DISTRACTOR_ID_UNRESOLVED",
            "Distractor ID '" + id + "' is missing from its dimension.");
          return result;
        }
        var display = map ? map[id] : id;
        objects[id] = display;
        result.push({ id: id, display: display });
        return result;
      }, []);
    }

    var sourceDistractors = resolveDistractors(
      sourceDistractorIds, sourceMap, sourceDistractorsField, sourceObjects
    );
    var targetDistractors = resolveDistractors(
      targetDistractorIds, targetMap, targetDistractorsField, targetObjects
    );

    function toObjects(values) {
      return Object.keys(values).map(function (id) {
        return { id: id, display: values[id] };
      });
    }

    return {
      valid: errors.length === 0,
      errors: errors,
      relations: relations,
      sources: toObjects(sourceObjects),
      targets: toObjects(targetObjects),
      sourceDistractors: sourceDistractors,
      targetDistractors: targetDistractors
    };
  }

  root.AnkiTemplateActivity = root.AnkiTemplateActivity || {};
  root.AnkiTemplateActivity.parse = parseActivityData;
  root.AnkiTemplateActivity.splitTable = splitTable;
}(typeof window !== "undefined" ? window : globalThis));
