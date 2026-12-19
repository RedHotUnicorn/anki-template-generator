/* Shared delimiter-aware table tokenization for Activity and Sequence parsers. */
(function (root) {
  "use strict";

  function split(input, rowSeparator, columnSeparator, maxColumnSplits) {
    var source = String(input == null ? "" : input)
      .replace(/\r\n?/g, "\n")
      .replace(/\n[ \t]*\n+/g, "\n");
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
                 (maxColumnSplits === undefined || row.length < maxColumnSplits) &&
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

  var api = root.AnkiTemplateTableTokenizer = root.AnkiTemplateTableTokenizer || {};
  api.split = split;
}(typeof window !== "undefined" ? window : globalThis));
