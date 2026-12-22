"""Normalized Component Mode v4 data values for Anki fields."""

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from types import MappingProxyType

from anki_template_generator.config.card_config_v4 import (
    CardConfigDiagnostic,
    CardConfigResolver,
)
from anki_template_generator.parsing import (
    ShapeDataError,
    ShapeDiagnostic,
    parse_field_value,
)


@dataclass(frozen=True)
class NormalizedScalar:
    """One Scalar field, preserved as its exact Anki field string."""

    field: str
    value: str
    shape: str = "scalar"


@dataclass(frozen=True)
class NormalizedList:
    """An ordered List of HTML-capable item strings."""

    field: str
    items: tuple[str, ...]
    separator: str
    shape: str = "list"


@dataclass(frozen=True)
class TableColumn:
    """One declared Table column and its logical value type."""

    name: str
    column_type: str


@dataclass(frozen=True)
class NormalizedTable:
    """A Table with named, typed row values."""

    field: str
    columns: tuple[TableColumn, ...]
    rows: tuple[Mapping[str, str | bool | Decimal], ...]
    row_separator: str
    column_separator: str
    shape: str = "table"


NormalizedField = NormalizedScalar | NormalizedList | NormalizedTable
NormalizedDiagnostic = CardConfigDiagnostic | ShapeDiagnostic


@dataclass(frozen=True)
class NormalizedCardData:
    """Successfully parsed field values plus non-fatal per-field diagnostics."""

    fields: Mapping[str, NormalizedField]
    diagnostics: tuple[NormalizedDiagnostic, ...]

    def get(self, field, default=None):
        return self.fields.get(field, default)

    def __getitem__(self, field):
        return self.fields[field]

    def __contains__(self, field):
        return field in self.fields


def normalize_field_value(field, raw_value, descriptor):
    """Parse and wrap one raw field as an immutable normalized Shape value."""
    if not isinstance(descriptor, Mapping):
        raise TypeError("Shape descriptor for {!r} must be a mapping".format(field))

    shape = descriptor.get("shape")
    parsed = parse_field_value(raw_value, descriptor, field=field)

    if shape == "scalar":
        return NormalizedScalar(field=field, value=parsed)

    if shape == "list":
        return NormalizedList(
            field=field,
            items=tuple(parsed),
            separator=descriptor.get("separator", "|"),
        )

    if shape == "table":
        columns = tuple(
            TableColumn(
                name=column["name"],
                column_type=column.get("type", "text"),
            )
            for column in descriptor["columns"]
        )
        rows = tuple(MappingProxyType(dict(row)) for row in parsed)
        return NormalizedTable(
            field=field,
            columns=columns,
            rows=rows,
            row_separator=descriptor.get("row_separator", "\n|"),
            column_separator=descriptor.get("column_separator", "~"),
        )

    # parse_field_value raises for an unsupported Shape; this is defensive.
    raise ValueError("Unsupported Shape {!r} for field {!r}".format(shape, field))


def normalize_card_fields(
    raw_fields,
    field_content,
    card_config_value=None,
    resolver=None,
):
    """Resolve per-note parser overrides and normalize each declared Anki field.

    A missing field is treated as an empty Anki field. A malformed field value
    generates diagnostics for that field while successfully parsed fields
    remain available to downstream renderers and task runtimes.
    """
    if not isinstance(raw_fields, Mapping):
        raise TypeError("raw_fields must be a mapping of Anki field names to strings")
    if not isinstance(field_content, Mapping):
        raise TypeError("field_content must be a mapping of Anki field Shapes")

    resolver = resolver or CardConfigResolver()
    resolution = resolver.resolve(field_content, card_config_value)
    normalized = {}
    diagnostics = list(resolution.diagnostics)

    for field_name, descriptor in resolution.field_content.items():
        try:
            raw_value = raw_fields.get(field_name, "")
            normalized[field_name] = normalize_field_value(
                field_name,
                raw_value,
                descriptor,
            )
        except ShapeDataError as error:
            diagnostics.extend(error.diagnostics)

    return NormalizedCardData(
        fields=MappingProxyType(normalized),
        diagnostics=tuple(diagnostics),
    )
