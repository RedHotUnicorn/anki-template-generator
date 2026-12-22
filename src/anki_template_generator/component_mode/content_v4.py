"""Static Anki-template markup for Component Mode v4 Content nodes.

This module emits template markup only. Anki supplies note-field values when the
card is rendered; List and Table values are parsed by the v4 browser runtime.
"""

from collections.abc import Mapping
import html
import json
import re


_FIELD_NAME_RE = re.compile(r"^(?=.*\S)[^{}<>\x00-\x1f]+$")
_ROLES = {"focus", "prompt", "recall", "hint", "context"}
_SHAPES = {"scalar", "list", "table"}
_PRESENTATION_MODES = {"all", "limit", "expand", "step"}


class ContentRenderError(ValueError):
    """Raised when a Content node cannot be rendered by the generic v4 renderer."""


def render_content_node(node, field_content):
    """Render one regular-HTML Content node as Anki Front/Back template markup.

    The Anki field remains the source of truth. Scalar fields are substituted
    directly as HTML; List and Table values are carried in an inert template
    element and rendered by the v4 runtime after Anki has substituted the field.
    Randomized Cloze selection/restoration is intentionally a separate runtime.
    """
    if not isinstance(node, Mapping):
        raise ContentRenderError("Content node must be an object.")
    if node.get("kind") != "content":
        raise ContentRenderError("Generic Content renderer requires kind 'content'.")

    source = node.get("source")
    if not isinstance(source, Mapping):
        raise ContentRenderError("Content node source must be a field reference.")
    field_name = source.get("field")
    if not isinstance(field_name, str) or not _FIELD_NAME_RE.fullmatch(field_name):
        raise ContentRenderError("Content node must reference a valid Anki field name.")

    if not isinstance(field_content, Mapping) or field_name not in field_content:
        raise ContentRenderError(
            "Field {!r} has no declared field_content Shape.".format(field_name)
        )
    descriptor = field_content[field_name]
    if not isinstance(descriptor, Mapping):
        raise ContentRenderError(
            "Shape descriptor for field {!r} must be an object.".format(field_name)
        )
    shape = descriptor.get("shape")
    if not isinstance(shape, str) or shape not in _SHAPES:
        raise ContentRenderError(
            "Field {!r} must declare a Scalar, List, or Table Shape.".format(field_name)
        )

    role = node.get("role")
    if not isinstance(role, str) or role not in _ROLES:
        raise ContentRenderError("Content node role must be one of the v4 roles.")

    render_mode = node.get("render", "anki_html")
    if render_mode != "anki_html":
        raise ContentRenderError(
            "The generic Content renderer supports render 'anki_html' only; "
            "Anki Cloze and Randomized Cloze use separate rendering paths."
        )

    presentation = node.get("presentation", {})
    if not isinstance(presentation, Mapping):
        raise ContentRenderError("Content presentation must be an object.")
    if "select" in presentation or "restore_on" in presentation:
        raise ContentRenderError(
            "Randomized Cloze selection/restoration is not part of generic Content rendering."
        )

    config = {
        "field": field_name,
        "shape": shape,
        "role": role,
    }
    if shape == "list":
        separator = descriptor.get("separator", "|")
        if not isinstance(separator, str) or not separator:
            raise ContentRenderError("List separator must be a non-empty string.")
        config["separator"] = separator
        config["presentation"] = _presentation_config(presentation, shape)
    elif shape == "table":
        columns = descriptor.get("columns")
        if not isinstance(columns, list) or not columns:
            raise ContentRenderError("Table Shape must declare at least one column.")
        normalized_columns = []
        seen_names = set()
        for column in columns:
            if not isinstance(column, Mapping):
                raise ContentRenderError("Each Table column descriptor must be an object.")
            name = column.get("name")
            column_type = column.get("type", "text")
            if (
                not isinstance(name, str)
                or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name)
                or name in seen_names
            ):
                raise ContentRenderError("Table columns must have unique identifier names.")
            if not isinstance(column_type, str) or column_type not in {"text", "boolean", "number"}:
                raise ContentRenderError(
                    "Table column {!r} has an unsupported type.".format(name)
                )
            seen_names.add(name)
            normalized_columns.append({"name": name, "type": column_type})
        config["columns"] = normalized_columns
        config["row_separator"] = descriptor.get("row_separator", "\n|")
        config["column_separator"] = descriptor.get("column_separator", "~")
        if (
            not isinstance(config["row_separator"], str)
            or not config["row_separator"]
            or not isinstance(config["column_separator"], str)
            or not config["column_separator"]
        ):
            raise ContentRenderError("Table separators must be non-empty strings.")
        if (
            config["row_separator"] in config["column_separator"]
            or config["column_separator"] in config["row_separator"]
        ):
            raise ContentRenderError("Table row and column separators must not overlap.")
        config["presentation"] = _presentation_config(
            presentation, shape, seen_names
        )
    else:
        config["presentation"] = _presentation_config(presentation, shape)

    label = node.get("label")
    if label is not None and not isinstance(label, str):
        raise ContentRenderError("Content label must be text.")

    config_attribute = _escape_anki_template_literals(
        json.dumps(config, ensure_ascii=False, separators=(",", ":")),
        quote=True,
    )
    field_attribute = html.escape(field_name, quote=True)
    label_markup = ""
    if label:
        label_markup = (
            '<span class="atg-v4-content__label">'
            + _escape_anki_template_literals(label, quote=False)
            + "</span>"
        )

    header_markup = (
        '<div class="atg-v4-content__header">'
        + label_markup
        + '<div class="atg-v4-content__controls" data-atg-v4-controls></div>'
        + "</div>"
    )

    if shape == "scalar":
        body_markup = (
            '<div class="atg-v4-content__body" data-atg-v4-output>'
            + "{{" + field_name + "}}"
            + "</div>"
        )
    else:
        body_markup = (
            '<template class="atg-v4-content__source" data-atg-v4-source>'
            + "{{" + field_name + "}}"
            + "</template>"
            + '<div class="atg-v4-content__body" data-atg-v4-output></div>'
        )

    content = (
        '<section class="atg-v4-content atg-v4-content--{}" '
        'data-atg-v4-content data-atg-v4-config="{}" data-atg-v4-field="{}">'
        .format(role, config_attribute, field_attribute)
        + header_markup
        + body_markup
        + "</section>"
    )

    # The condition keeps the label and controls from appearing for an empty
    # source field. A non-empty field that parses to no List/Table records is
    # hidden by the runtime.
    return "{{#" + field_name + "}}" + content + "{{/" + field_name + "}}"


def content_node_requires_runtime(node, field_content):
    """Return whether a Content node needs the v4 List/Table browser runtime."""
    source = node.get("source", {}) if isinstance(node, Mapping) else {}
    field_name = source.get("field") if isinstance(source, Mapping) else None
    descriptor = field_content.get(field_name) if isinstance(field_content, Mapping) else None
    return (
        isinstance(descriptor, Mapping)
        and isinstance(descriptor.get("shape"), str)
        and descriptor.get("shape") in {"list", "table"}
    )


def _presentation_config(presentation, shape, column_names=None):
    if shape == "scalar":
        if presentation:
            raise ContentRenderError("Scalar Content does not use List/Table presentation options.")
        return {}

    normalized = {}
    if shape == "list":
        unsupported = set(presentation) - {
            "mode", "limit", "initial_visible", "display_limit", "order"
        }
        if unsupported:
            raise ContentRenderError(
                "Unsupported List presentation option(s): {}.".format(
                    ", ".join(sorted(unsupported))
                )
            )
        mode = presentation.get("mode", "expand")
        if not isinstance(mode, str) or mode not in _PRESENTATION_MODES:
            raise ContentRenderError("Unsupported Content presentation mode {!r}.".format(mode))
        normalized["mode"] = mode
        if mode == "limit":
            limit = presentation.get("limit")
            if not _positive_integer(limit):
                raise ContentRenderError("Presentation mode 'limit' requires a positive integer limit.")
            normalized["limit"] = limit
        elif "limit" in presentation:
            raise ContentRenderError("Presentation limit is only valid with mode 'limit'.")

        if mode == "expand":
            initial_visible = presentation.get("initial_visible", 1)
            if not _positive_integer(initial_visible):
                raise ContentRenderError("Presentation initial_visible must be a positive integer.")
            normalized["initial_visible"] = initial_visible
            display_limit = presentation.get("display_limit")
            if display_limit is not None:
                if not _positive_integer(display_limit):
                    raise ContentRenderError("Presentation display_limit must be a positive integer.")
                if display_limit < initial_visible:
                    raise ContentRenderError(
                        "Presentation display_limit must be at least initial_visible."
                    )
                normalized["display_limit"] = display_limit
        elif "initial_visible" in presentation or "display_limit" in presentation:
            raise ContentRenderError(
                "initial_visible and display_limit are only valid with mode 'expand'."
            )

        order = presentation.get("order", "original")
        if isinstance(order, Mapping):
            raise ContentRenderError("Column sorting requires a Table source.")
        if not isinstance(order, str) or order not in ("original", "random"):
            raise ContentRenderError("List order must be 'original' or 'random'.")
        normalized["order"] = order
        return normalized

    unsupported = set(presentation) - {"order", "show_columns"}
    if unsupported:
        raise ContentRenderError(
            "Unsupported Table presentation option(s): {}.".format(
                ", ".join(sorted(unsupported))
            )
        )

    order = presentation.get("order", "original")
    if order in ("original", "random"):
        normalized["order"] = order
    elif isinstance(order, Mapping):
        by = order.get("by")
        direction = order.get("direction", "asc")
        if not isinstance(by, str) or not by:
            raise ContentRenderError("Column sort requires a non-empty 'by' value.")
        if column_names is None or by not in column_names:
            raise ContentRenderError("Column sort references an unknown Table column.")
        if not isinstance(direction, str) or direction not in ("asc", "desc"):
            raise ContentRenderError("Column sort direction must be 'asc' or 'desc'.")
        unsupported_order_keys = set(order) - {"by", "direction"}
        if unsupported_order_keys:
            raise ContentRenderError("Column sort contains unsupported options.")
        normalized["order"] = {"by": by, "direction": direction}
    else:
        raise ContentRenderError("Table order must be 'original', 'random', or a column sort.")

    if "show_columns" in presentation:
        show_columns = presentation["show_columns"]
        if (
            not isinstance(show_columns, list)
            or any(not isinstance(item, str) or not item for item in show_columns)
            or len(show_columns) != len(set(show_columns))
        ):
            raise ContentRenderError("show_columns must be an array of unique column names.")
        unknown_columns = set(show_columns) - (column_names or set())
        if unknown_columns:
            raise ContentRenderError("show_columns references an unknown Table column.")
        normalized["show_columns"] = list(show_columns)

    return normalized


def _positive_integer(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _escape_anki_template_literals(value, *, quote):
    """Escape HTML and prevent config text from becoming Anki template syntax."""
    escaped = html.escape(value, quote=quote)
    return escaped.replace("{{", "&#123;&#123;").replace("}}", "&#125;&#125;")
