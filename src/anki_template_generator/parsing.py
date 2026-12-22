"""Shape-aware parsing for Component Mode v4 Anki field values.

The parser is deliberately independent of the v3 configuration/runtime path.
It converts field text into Scalar values, List records, or typed Table rows.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import re


_COLUMN_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_NUMBER_RE = re.compile(
    r"^[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?$"
)
_VOID_HTML_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}


@dataclass(frozen=True)
class ShapeDiagnostic:
    """One actionable error in a field value."""

    field: str
    code: str
    message: str
    row: int | None = None

    def __str__(self):
        location = self.field
        if self.row is not None:
            location = "{}[row {}]".format(location, self.row)
        return "{}: {}".format(location, self.message)


class ShapeDataError(ValueError):
    """Raised when a field value cannot be parsed or violates its consumer contract."""

    def __init__(self, diagnostics):
        self.diagnostics = tuple(diagnostics)
        super().__init__("\n".join(str(item) for item in self.diagnostics))


def parse_field_value(raw_value, descriptor, field="<field>"):
    """Parse one Anki field according to its v4 Shape descriptor.

    Scalar returns the exact field string. List returns a list of HTML-capable
    records. Table returns dictionaries keyed by declared column name, with
    boolean cells as bool and number cells as finite Decimal values.
    """
    if not isinstance(descriptor, Mapping):
        _raise(field, "SHAPE_DESCRIPTOR_INVALID", "Shape descriptor must be an object.")
    shape = descriptor.get("shape")
    if shape == "scalar":
        return parse_scalar(raw_value, field=field)
    if shape == "list":
        return parse_list(
            raw_value,
            separator=descriptor.get("separator", "|"),
            field=field,
        )
    if shape == "table":
        return parse_table(raw_value, descriptor, field=field)
    _raise(
        field,
        "SHAPE_UNSUPPORTED",
        "Shape must be 'scalar', 'list', or 'table'.",
    )


def parse_scalar(raw_value, field="<field>"):
    """Return a Scalar field without trimming, splitting, or interpreting HTML."""
    return _require_text(raw_value, field)


def parse_list(raw_value, separator="|", field="<field>"):
    """Split a List while respecting escapes and delimiters inside HTML tags.

    A delimiter inside a quoted HTML attribute or comment is literal. A
    delimiter in text is structural unless escaped. Open HTML tags are closed
    at each split and reopened for the next record, matching the existing
    repeatable-list behavior.
    """
    source = _require_text(raw_value, field)
    if not isinstance(separator, str) or not separator:
        _raise(
            field,
            "LIST_SEPARATOR_INVALID",
            "List separator must be a non-empty string.",
        )

    records = []
    current = []
    open_tags = []
    index = 0

    while index < len(source):
        if source[index] == "\\":
            if source.startswith(separator, index + 1):
                current.append(separator)
                index += len(separator) + 1
            elif index + 1 < len(source) and source[index + 1] == "\\":
                current.append("\\")
                index += 2
            else:
                current.append("\\")
                index += 1
        elif source.startswith(separator, index):
            records.append(("".join(current) + _close_html_tags(open_tags)).strip())
            current = [tag["raw"] for tag in open_tags]
            index += len(separator)
        elif source[index] == "<":
            tag = _read_html_tag(source, index)
            if tag is None:
                current.append(source[index])
                index += 1
                continue
            current.append(tag["raw"])
            if tag.get("name") and tag["closing"]:
                for open_index in range(len(open_tags) - 1, -1, -1):
                    if open_tags[open_index]["name"] == tag["name"]:
                        del open_tags[open_index:]
                        break
            elif (
                tag.get("name")
                and not tag["self_closing"]
                and tag["name"] not in _VOID_HTML_TAGS
            ):
                open_tags.append(tag)
            index += len(tag["raw"])
        else:
            current.append(source[index])
            index += 1

    records.append(("".join(current) + _close_html_tags(open_tags)).strip())
    return [record for record in records if record]


def parse_table(raw_value, descriptor, field="<field>"):
    """Parse a Table into typed row dictionaries.

    Empty rows are ignored. Every non-empty row must have exactly the declared
    number of cells. Text is preserved as trimmed text; boolean accepts true or
    false case-insensitively; number returns an exact finite Decimal.
    """
    source = _require_text(raw_value, field)
    if not isinstance(descriptor, Mapping):
        _raise(field, "TABLE_DESCRIPTOR_INVALID", "Table descriptor must be an object.")

    columns = descriptor.get("columns")
    if not isinstance(columns, list) or not columns:
        _raise(
            field,
            "TABLE_COLUMNS_INVALID",
            "Table must declare at least one column.",
        )

    normalized_columns = []
    seen_names = set()
    diagnostics = []
    for index, column in enumerate(columns, start=1):
        if not isinstance(column, Mapping):
            diagnostics.append(
                ShapeDiagnostic(
                    field,
                    "TABLE_COLUMN_INVALID",
                    "Column {} must be an object.".format(index),
                )
            )
            continue
        name = column.get("name")
        if not isinstance(name, str) or not _COLUMN_NAME_RE.fullmatch(name):
            diagnostics.append(
                ShapeDiagnostic(
                    field,
                    "TABLE_COLUMN_NAME_INVALID",
                    "Column {} must have a valid identifier name.".format(index),
                )
            )
            continue
        if name in seen_names:
            diagnostics.append(
                ShapeDiagnostic(
                    field,
                    "TABLE_COLUMN_DUPLICATE",
                    "Column name {!r} is duplicated.".format(name),
                )
            )
            continue
        seen_names.add(name)
        column_type = column.get("type", "text")
        if not isinstance(column_type, str) or column_type not in {"text", "boolean", "number"}:
            diagnostics.append(
                ShapeDiagnostic(
                    field,
                    "TABLE_COLUMN_TYPE_INVALID",
                    "Column {!r} has unsupported type {!r}.".format(
                        name, column_type
                    ),
                )
            )
            continue
        normalized_columns.append((name, column_type))

    row_separator = descriptor.get("row_separator", "\n|")
    column_separator = descriptor.get("column_separator", "~")
    if not isinstance(row_separator, str) or not row_separator:
        diagnostics.append(
            ShapeDiagnostic(
                field,
                "TABLE_ROW_SEPARATOR_INVALID",
                "Table row separator must be a non-empty string.",
            )
        )
    if not isinstance(column_separator, str) or not column_separator:
        diagnostics.append(
            ShapeDiagnostic(
                field,
                "TABLE_COLUMN_SEPARATOR_INVALID",
                "Table column separator must be a non-empty string.",
            )
        )
    if (
        isinstance(row_separator, str)
        and row_separator
        and isinstance(column_separator, str)
        and column_separator
        and (
            row_separator in column_separator
            or column_separator in row_separator
        )
    ):
        diagnostics.append(
            ShapeDiagnostic(
                field,
                "TABLE_SEPARATORS_OVERLAP",
                "Table row and column separators must not contain one another.",
            )
        )
    if diagnostics:
        raise ShapeDataError(diagnostics)

    tokenized_rows = _split_table(
        source,
        row_separator=row_separator,
        column_separator=column_separator,
    )
    parsed_rows = []
    diagnostics = []
    for row_number, cells in enumerate(tokenized_rows, start=1):
        if len(cells) != len(normalized_columns):
            diagnostics.append(
                ShapeDiagnostic(
                    field,
                    "TABLE_ROW_WIDTH",
                    "Expected {} cells but found {}.".format(
                        len(normalized_columns), len(cells)
                    ),
                    row=row_number,
                )
            )
            continue

        parsed_row = {}
        row_invalid = False
        for (name, column_type), cell in zip(normalized_columns, cells):
            try:
                parsed_row[name] = _parse_typed_cell(cell, column_type)
            except ValueError as error:
                diagnostics.append(
                    ShapeDiagnostic(
                        field,
                        "TABLE_{}_INVALID".format(column_type.upper()),
                        "Column {!r}: {}".format(name, error),
                        row=row_number,
                    )
                )
                row_invalid = True
        if not row_invalid:
            parsed_rows.append(parsed_row)

    if diagnostics:
        raise ShapeDataError(diagnostics)
    return parsed_rows


def validate_relation_data(
    source_rows,
    target_rows,
    expected_rows,
    source_field="source_pool",
    target_field="target_pool",
    relations_field="expected_relations",
):
    """Validate parsed Relation tables and return expected (source_id, target_id) pairs."""
    diagnostics = []
    source_ids = _validate_relation_pool(
        source_rows, source_field, "source", diagnostics
    )
    target_ids = _validate_relation_pool(
        target_rows, target_field, "target", diagnostics
    )

    expected_pairs = []
    seen_pairs = set()
    for row_number, row in enumerate(expected_rows, start=1):
        if not isinstance(row, Mapping):
            diagnostics.append(
                ShapeDiagnostic(
                    relations_field,
                    "RELATION_PAIR_ROW_INVALID",
                    "Expected relation row must be an object.",
                    row=row_number,
                )
            )
            continue
        source_id = row.get("source_id")
        target_id = row.get("target_id")
        if not isinstance(source_id, str) or not source_id:
            diagnostics.append(
                ShapeDiagnostic(
                    relations_field,
                    "RELATION_SOURCE_ID_EMPTY",
                    "Expected relation Source ID must not be empty.",
                    row=row_number,
                )
            )
        if not isinstance(target_id, str) or not target_id:
            diagnostics.append(
                ShapeDiagnostic(
                    relations_field,
                    "RELATION_TARGET_ID_EMPTY",
                    "Expected relation Target ID must not be empty.",
                    row=row_number,
                )
            )
        if not isinstance(source_id, str) or not source_id:
            continue
        if not isinstance(target_id, str) or not target_id:
            continue

        pair = (source_id, target_id)
        if pair in seen_pairs:
            diagnostics.append(
                ShapeDiagnostic(
                    relations_field,
                    "RELATION_PAIR_DUPLICATE",
                    "Expected relation {!r} is duplicated.".format(pair),
                    row=row_number,
                )
            )
            continue
        seen_pairs.add(pair)
        if source_id not in source_ids:
            diagnostics.append(
                ShapeDiagnostic(
                    relations_field,
                    "RELATION_SOURCE_ID_UNRESOLVED",
                    "Source ID {!r} is missing from {!r}.".format(
                        source_id, source_field
                    ),
                    row=row_number,
                )
            )
        if target_id not in target_ids:
            diagnostics.append(
                ShapeDiagnostic(
                    relations_field,
                    "RELATION_TARGET_ID_UNRESOLVED",
                    "Target ID {!r} is missing from {!r}.".format(
                        target_id, target_field
                    ),
                    row=row_number,
                )
            )
        expected_pairs.append(pair)

    if diagnostics:
        raise ShapeDataError(diagnostics)
    return tuple(expected_pairs)


def validate_reorder_data(rows, field="items"):
    """Validate unique finite numeric Reorder positions and return canonical order."""
    diagnostics = []
    seen_positions = set()
    for row_number, row in enumerate(rows, start=1):
        if not isinstance(row, Mapping):
            diagnostics.append(
                ShapeDiagnostic(
                    field,
                    "REORDER_ROW_INVALID",
                    "Reorder row must be an object.",
                    row=row_number,
                )
            )
            continue
        value = row.get("value")
        if not isinstance(value, str):
            diagnostics.append(
                ShapeDiagnostic(
                    field,
                    "REORDER_VALUE_INVALID",
                    "Value must be text.",
                    row=row_number,
                )
            )
        position = row.get("position")
        if not isinstance(position, Decimal) or not position.is_finite():
            diagnostics.append(
                ShapeDiagnostic(
                    field,
                    "REORDER_POSITION_INVALID",
                    "Position must be a finite parsed number.",
                    row=row_number,
                )
            )
            continue
        if position in seen_positions:
            diagnostics.append(
                ShapeDiagnostic(
                    field,
                    "REORDER_POSITION_DUPLICATE",
                    "Position {!r} is duplicated.".format(position),
                    row=row_number,
                )
            )
        seen_positions.add(position)

    if diagnostics:
        raise ShapeDataError(diagnostics)
    return tuple(sorted(rows, key=lambda row: row["position"]))


def _validate_relation_pool(rows, field, side, diagnostics):
    identifiers = set()
    for row_number, row in enumerate(rows, start=1):
        if not isinstance(row, Mapping):
            diagnostics.append(
                ShapeDiagnostic(
                    field,
                    "RELATION_{}_ROW_INVALID".format(side.upper()),
                    "Pool row must be an object.",
                    row=row_number,
                )
            )
            continue
        identifier = row.get("id")
        display = row.get("short")
        if not isinstance(identifier, str) or not identifier:
            diagnostics.append(
                ShapeDiagnostic(
                    field,
                    "RELATION_{}_ID_EMPTY".format(side.upper()),
                    "Pool ID must not be empty.",
                    row=row_number,
                )
            )
        elif identifier in identifiers:
            diagnostics.append(
                ShapeDiagnostic(
                    field,
                    "RELATION_{}_ID_DUPLICATE".format(side.upper()),
                    "Pool ID {!r} is duplicated.".format(identifier),
                    row=row_number,
                )
            )
        else:
            identifiers.add(identifier)
        if not isinstance(display, str) or not display:
            diagnostics.append(
                ShapeDiagnostic(
                    field,
                    "RELATION_{}_SHORT_EMPTY".format(side.upper()),
                    "Pool short display value must not be empty.",
                    row=row_number,
                )
            )
    return identifiers


def _parse_typed_cell(value, column_type):
    if column_type == "text":
        return value
    if column_type == "boolean":
        lowered = value.casefold()
        if lowered == "true":
            return True
        if lowered == "false":
            return False
        raise ValueError("expected 'true' or 'false', found {!r}".format(value))
    if column_type == "number":
        if not _NUMBER_RE.fullmatch(value):
            raise ValueError("expected a finite number, found {!r}".format(value))
        try:
            number = Decimal(value)
        except InvalidOperation:
            raise ValueError("expected a finite number, found {!r}".format(value))
        if not number.is_finite():
            raise ValueError("number must be finite")
        return number
    raise ValueError("unsupported column type {!r}".format(column_type))


def _split_table(raw_value, row_separator, column_separator):
    """Tokenize a Table using the v4 row/column escape grammar."""
    source = raw_value.replace("\r\n", "\n").replace("\r", "\n")
    source = re.sub(r"\n[ \t]*\n+", "\n", source)
    marker = row_separator.rsplit("\n", 1)[-1]
    if marker and source.lstrip().startswith(marker):
        source = source.lstrip()[len(marker):]

    rows = []
    row = []
    cell = []
    index = 0
    while index < len(source):
        if source[index] == "\\":
            if source.startswith("\\", index + 1):
                cell.append("\\")
                index += 2
            elif source.startswith(row_separator, index + 1):
                cell.append(row_separator)
                index += len(row_separator) + 1
            elif source.startswith(column_separator, index + 1):
                cell.append(column_separator)
                index += len(column_separator) + 1
            else:
                cell.append("\\")
                index += 1
        elif source.startswith(row_separator, index):
            row.append("".join(cell).strip())
            if any(value for value in row):
                rows.append(row)
            row = []
            cell = []
            index += len(row_separator)
        elif source.startswith(column_separator, index):
            row.append("".join(cell).strip())
            cell = []
            index += len(column_separator)
        else:
            cell.append(source[index])
            index += 1

    row.append("".join(cell).strip())
    if any(value for value in row):
        rows.append(row)
    return rows


def _read_html_tag(source, start):
    if source.startswith("<!--", start):
        comment_end = source.find("-->", start + 4)
        if comment_end == -1:
            return None
        return {"raw": source[start:comment_end + 3]}

    quote = None
    end = start + 1
    while end < len(source):
        character = source[end]
        if quote:
            if character == quote:
                quote = None
        elif character in {'"', "'"}:
            quote = character
        elif character == ">":
            break
        end += 1
    if end == len(source):
        return None

    raw = source[start:end + 1]
    match = re.match(r"^<\s*(/?)\s*([A-Za-z][A-Za-z0-9:-]*)", raw)
    if not match:
        return {"raw": raw}
    return {
        "raw": raw,
        "name": match.group(2).lower(),
        "closing": bool(match.group(1)),
        "self_closing": bool(re.search(r"/\s*>$", raw)),
    }


def _close_html_tags(open_tags):
    return "".join(
        "</{}>".format(tag["name"])
        for tag in reversed(open_tags)
    )


def _require_text(value, field):
    if not isinstance(value, str):
        _raise(
            field,
            "FIELD_VALUE_NOT_TEXT",
            "Anki field value must be a string.",
        )
    return value


def _raise(field, code, message):
    raise ShapeDataError([ShapeDiagnostic(field, code, message)])
