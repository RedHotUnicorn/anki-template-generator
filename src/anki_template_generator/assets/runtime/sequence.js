/* Sequence table parsing and canonical-order construction. */
(function (root) {
  "use strict";

  var api = root.AnkiTemplateSequence = root.AnkiTemplateSequence || {};

  function splitTable(input, rowSeparator, columnSeparator, maxColumnSplits) {
    return root.AnkiTemplateTableTokenizer.split(
      input, rowSeparator, columnSeparator, maxColumnSplits
    );
  }

  function fail(errors, row, code, message) {
    errors.push({ row: row, code: code, message: message });
  }

  function parseSequenceData(raw, config) {
    config = config || {};
    var fieldContent = config.field_content || {};
    var columns = Array.isArray(fieldContent.columns) ? fieldContent.columns : [];
    var rowSeparator = fieldContent.row_separator || "\n|";
    var columnSeparator = fieldContent.column_separator || "~";
    var errors = [];
    var positionIndex = -1;
    var valueIndex = -1;

    columns.forEach(function (column, index) {
      if (column && column.name === config.position_column) positionIndex = index;
      if (column && column.name === config.value_column) valueIndex = index;
    });
    if (typeof raw !== "string" || !raw.trim()) {
      fail(errors, 0, "SEQUENCE_FIELD_REQUIRED", "The Sequence field is required and must not be empty.");
    }
    if (!columns.length || positionIndex < 0 || valueIndex < 0 ||
        columns[positionIndex].type !== "number" ||
        columns[valueIndex].type !== "text" || positionIndex === valueIndex) {
      fail(errors, 0, "SEQUENCE_CONFIG_INVALID", "Sequence must reference one numeric position column and one text value column.");
      return { valid: false, errors: errors, items: [], canonicalIds: [] };
    }

    var parsedRows = splitTable(
      raw, rowSeparator, columnSeparator, Math.max(0, columns.length - 1)
    );
    var seenPositions = Object.create(null);
    var items = [];
    parsedRows.forEach(function (cells, index) {
      var rowNumber = index + 1;
      if (cells.length !== columns.length) {
        fail(errors, rowNumber, "SEQUENCE_ROW_INVALID",
          "Each Sequence row must contain exactly " + columns.length + " columns.");
        return;
      }
      var positionText = cells[positionIndex] || "";
      var display = cells[valueIndex] || "";
      if (!positionText || !display) {
        fail(errors, rowNumber, "SEQUENCE_ROW_EMPTY",
          "Each Sequence row needs a numeric position and a non-empty display value.");
        return;
      }
      var position = Number(positionText);
      if (typeof position !== "number" || !isFinite(position)) {
        fail(errors, rowNumber, "SEQUENCE_POSITION_INVALID",
          "Sequence position values must be finite numbers.");
        return;
      }
      var positionKey = "$" + String(position);
      if (Object.prototype.hasOwnProperty.call(seenPositions, positionKey)) {
        fail(errors, rowNumber, "SEQUENCE_POSITION_DUPLICATE",
          "Sequence position values must be unique.");
        return;
      }
      seenPositions[positionKey] = true;
      items.push({
        id: "row-" + rowNumber,
        sourceIndex: rowNumber - 1,
        position: position,
        display: display
      });
    });

    if (!items.length && errors.length === 0) {
      fail(errors, 0, "SEQUENCE_NO_ROWS", "The Sequence field contains no rows.");
    }
    var canonicalItems = items.slice().sort(function (left, right) {
      return left.position - right.position;
    });
    return {
      valid: errors.length === 0,
      errors: errors,
      items: items,
      canonicalIds: canonicalItems.map(function (item) { return item.id; })
    };
  }

  function shuffleIds(ids, random) {
    random = typeof random === "function" ? random : Math.random;
    var copy = ids.slice();
    for (var index = copy.length - 1; index > 0; index -= 1) {
      var target = Math.floor(random() * (index + 1));
      var current = copy[index];
      copy[index] = copy[target];
      copy[target] = current;
    }
    return copy;
  }

  api.splitTable = splitTable;
  api.parse = parseSequenceData;
  api.shuffleIds = shuffleIds;
})(typeof window !== "undefined" ? window : globalThis);
