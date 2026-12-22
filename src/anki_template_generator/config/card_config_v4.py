"""Bounded per-note CardConfig overrides for Component Mode v4."""

from collections.abc import Mapping
from dataclasses import dataclass
import json
from types import MappingProxyType


@dataclass(frozen=True)
class CardConfigDiagnostic:
    """A non-fatal CardConfig warning; template defaults remain usable."""

    code: str
    message: str
    field: str | None = None

    @property
    def level(self):
        return "warning"


@dataclass(frozen=True)
class CardConfigResolution:
    """Effective field descriptors and warnings produced by CardConfig."""

    field_content: Mapping[str, Mapping]
    diagnostics: tuple[CardConfigDiagnostic, ...]


class CardConfigResolver:
    """Resolve the v4 CardConfig JSON field against template Shape defaults.

    V4 currently supports only parser-separator overrides:
    - List: separator
    - Table: row_separator and column_separator

    Shape and column definitions are immutable. Component-specific overrides
    are intentionally unsupported until v4 defines their individual contracts.
    """

    def resolve(self, field_content, card_config_value=None):
        if not isinstance(field_content, Mapping):
            raise TypeError("field_content must be a mapping")

        resolved = {
            field_name: _copy_descriptor(descriptor)
            for field_name, descriptor in field_content.items()
        }
        diagnostics = []

        if card_config_value is None or (
            isinstance(card_config_value, str) and not card_config_value.strip()
        ):
            return _result(resolved, diagnostics)

        if not isinstance(card_config_value, str):
            diagnostics.append(
                CardConfigDiagnostic(
                    "CARD_CONFIG_VALUE_INVALID",
                    "CardConfig field must contain JSON text; template defaults are used.",
                )
            )
            return _result(resolved, diagnostics)

        try:
            parsed = json.loads(card_config_value)
        except (json.JSONDecodeError, TypeError):
            diagnostics.append(
                CardConfigDiagnostic(
                    "CARD_CONFIG_JSON_INVALID",
                    "CardConfig is not valid JSON; template defaults are used.",
                )
            )
            return _result(resolved, diagnostics)

        if not isinstance(parsed, Mapping):
            diagnostics.append(
                CardConfigDiagnostic(
                    "CARD_CONFIG_ROOT_INVALID",
                    "CardConfig JSON must contain an object; template defaults are used.",
                )
            )
            return _result(resolved, diagnostics)

        for key in parsed:
            if key not in {"fields", "components"}:
                diagnostics.append(
                    CardConfigDiagnostic(
                        "CARD_CONFIG_ROOT_KEY_UNSUPPORTED",
                        "Unsupported CardConfig root key {!r}; it is ignored.".format(key),
                    )
                )

        fields = parsed.get("fields", {})
        if not isinstance(fields, Mapping):
            diagnostics.append(
                CardConfigDiagnostic(
                    "CARD_CONFIG_FIELDS_INVALID",
                    "CardConfig 'fields' must be an object; all field overrides are ignored.",
                )
            )
            fields = {}

        for field_name, override in fields.items():
            if field_name not in resolved:
                diagnostics.append(
                    CardConfigDiagnostic(
                        "CARD_CONFIG_FIELD_UNKNOWN",
                        "CardConfig references unknown field {!r}; the entry is ignored.".format(
                            field_name
                        ),
                        field=str(field_name),
                    )
                )
                continue

            base = resolved[field_name]
            if not isinstance(override, Mapping):
                diagnostics.append(
                    CardConfigDiagnostic(
                        "CARD_CONFIG_FIELD_OVERRIDE_INVALID",
                        "Override must be an object; template defaults are used.",
                        field=field_name,
                    )
                )
                continue

            shape = base.get("shape")
            allowed = (
                {"separator"} if shape == "list"
                else {"row_separator", "column_separator"} if shape == "table"
                else set()
            )
            unsupported = [key for key in override if key not in allowed]
            if unsupported:
                diagnostics.append(
                    CardConfigDiagnostic(
                        "CARD_CONFIG_OVERRIDE_UNSUPPORTED",
                        "Unsupported {} override option(s): {}; template defaults are used.".format(
                            shape or "unknown Shape",
                            ", ".join(sorted(str(key) for key in unsupported)),
                        ),
                        field=field_name,
                    )
                )
                continue

            candidate = dict(base)
            invalid_value = False
            for key, value in override.items():
                if not isinstance(value, str) or not value:
                    diagnostics.append(
                        CardConfigDiagnostic(
                            "CARD_CONFIG_SEPARATOR_INVALID",
                            "{} must be a non-empty string; template defaults are used.".format(
                                key
                            ),
                            field=field_name,
                        )
                    )
                    invalid_value = True
                    break
                candidate[key] = value

            if invalid_value:
                continue

            if shape == "table":
                row_separator = candidate.get("row_separator", "\n|")
                column_separator = candidate.get("column_separator", "~")
                if (
                    row_separator in column_separator
                    or column_separator in row_separator
                ):
                    diagnostics.append(
                        CardConfigDiagnostic(
                            "CARD_CONFIG_TABLE_SEPARATORS_OVERLAP",
                            "Row and column separators must not contain one another; template defaults are used.",
                            field=field_name,
                        )
                    )
                    continue

            resolved[field_name] = candidate

        components = parsed.get("components", {})
        if not isinstance(components, Mapping):
            diagnostics.append(
                CardConfigDiagnostic(
                    "CARD_CONFIG_COMPONENTS_INVALID",
                    "CardConfig 'components' must be an object; component overrides are ignored.",
                )
            )
        elif components:
            diagnostics.append(
                CardConfigDiagnostic(
                    "CARD_CONFIG_COMPONENT_OVERRIDES_UNSUPPORTED",
                    "Component-specific CardConfig overrides are not part of the current v4 contract; they are ignored.",
                )
            )

        return _result(resolved, diagnostics)


def resolve_card_config(field_content, card_config_value=None):
    """Convenience function for resolving v4 per-note field overrides."""
    return CardConfigResolver().resolve(field_content, card_config_value)


def _copy_descriptor(descriptor):
    if not isinstance(descriptor, Mapping):
        return descriptor
    copied = dict(descriptor)
    columns = copied.get("columns")
    if isinstance(columns, list):
        copied["columns"] = [
            dict(column) if isinstance(column, Mapping) else column
            for column in columns
        ]
    return copied


def _result(field_content, diagnostics):
    frozen_descriptors = {
        name: MappingProxyType(descriptor)
        if isinstance(descriptor, Mapping)
        else descriptor
        for name, descriptor in field_content.items()
    }
    return CardConfigResolution(
        field_content=MappingProxyType(frozen_descriptors),
        diagnostics=tuple(diagnostics),
    )
