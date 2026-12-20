"""Repeatable component markup shared by list component types."""

import html
import json

from anki_template_generator.components.heading import component_heading_copy
from anki_template_generator.rendering.html import _component_field_guard


def _repeatable_component_markup(component, style):
    field_name = component["field"]
    field_content = component["field_content"]
    initial_visible = component["initial_visible"]
    display_limit = component["display_limit"]
    item_style = component.get("item_style", style)
    item_labels = {
        "definition": "Definition",
        "example": "Example",
        "mnemonic": "Mnemonic",
    }
    attributes = [
        'class="anki-field-list anki-component__list"',
        "data-anki-list",
        'data-anki-field="{}"'.format(html.escape(field_name, quote=True)),
        'data-separator="{}"'.format(html.escape(field_content["separator"], quote=True)),
        'data-display-mode="{}"'.format(component["display_mode"]),
        'data-overflow="{}"'.format(component["legacy_overflow"]),
        'data-item-style="{}"'.format(item_style),

        'data-order="{}"'.format(component["order"]),
        'data-item-label="{}"'.format(item_labels[style]),
        'data-anki-action-scope="{}"'.format(
            html.escape(component["action_scope"], quote=True)
        ),
    ]
    if initial_visible is not None:
        attributes.append('data-initial-visible="{}"'.format(initial_visible))
        attributes.append('data-max-items="{}"'.format(initial_visible))
    if display_limit is not None:
        attributes.append('data-display-limit="{}"'.format(display_limit))
        if component["display_mode"] == "limit":
            attributes.append('data-max-items="{}"'.format(display_limit))
    return '<div ' + " ".join(attributes) + '>{{' + field_name + '}}</div>'


def _component_display_attributes(component, *, legacy_heading=False):
    field_name = component["field"]
    component_type = component["type"]
    heading_has_text = (
        component_type == "collection"
        or legacy_heading
        or bool(component.get("label") and component["label"].strip())
        or bool(component.get("show_field_name", False))
    )
    show_label = (
        "true"
        if component.get("show_label", False) and heading_has_text
        else "false"
    )
    return (
        ' data-atg-field="' + html.escape(field_name, quote=True) + '"'
        ' data-atg-component-type="' + html.escape(component_type, quote=True) + '"'
        ' data-atg-show-label="' + show_label + '"'
    )



def _repeatable_component_heading(component, component_type, legacy=None):
    if legacy:
        eyebrow, default_label = legacy
        fallback_to_field = False
    else:
        eyebrow = component_type
        default_label = None
        # Collection retains its task-specific field title. Informational
        # sections use only an explicitly configured display label.
        fallback_to_field = component_type == "COLLECTION"
    return (
        '<div class="anki-component__heading">'
        + component_heading_copy(
            component,
            eyebrow,
            default_label=default_label,
            fallback_to_field=fallback_to_field,
        )
        + '<div class="anki-field-list__controls" data-atg-list-controls></div>'
        + '</div>'
    )



def render_definition_list_component(component, *, legacy_heading=False):
    content = (
        '<section class="anki-component anki-component--definition-list"' + _component_display_attributes(component, legacy_heading=legacy_heading) + '>'
        + _repeatable_component_heading(
            component,
            "DEFINITION",
            ("CORE", "Definitions") if legacy_heading else None,
        )
        + _repeatable_component_markup(component, "definition")
        + "</section>"
    )
    return _component_field_guard(component["field"], content)


def render_example_list_component(component, *, legacy_heading=False):
    content = (
        '<section class="anki-component anki-component--example-list"' + _component_display_attributes(component, legacy_heading=legacy_heading) + '>'
        + _repeatable_component_heading(
            component,
            "EXAMPLE",
            ("IN CONTEXT", "Examples") if legacy_heading else None,
        )
        + _repeatable_component_markup(component, "example")
        + "</section>"
    )
    return _component_field_guard(component["field"], content)


def render_mnemonic_component(component, *, legacy_heading=False):
    content = (
        '<aside class="anki-component anki-component--mnemonic"' + _component_display_attributes(component, legacy_heading=legacy_heading) + '>'
        + _repeatable_component_heading(
            component,
            "HINT",
            ("MEMORY", "Mnemonics") if legacy_heading else None,
        )
        + _repeatable_component_markup(component, "mnemonic")
        + "</aside>"
    )
    return _component_field_guard(component["field"], content)


def render_collection_component(component, *, legacy_heading=False):
    """Render a structured delimited table through the shared repeatable runtime."""
    field_name = component["field"]
    field_content = component["field_content"]
    selection = component["selection"]
    order = component["order"]
    schema = html.escape(
        json.dumps(field_content["columns"], ensure_ascii=False, separators=(",", ":")),
        quote=True,
    )
    visible_columns = html.escape(
        json.dumps(component["show_columns"], ensure_ascii=False, separators=(",", ":")),
        quote=True,
    )
    row_separator = html.escape(field_content["row_separator"], quote=True)
    row_separator = row_separator.replace("\n", "&#10;").replace("\r", "&#13;")
    column_separator = html.escape(field_content["column_separator"], quote=True)

    attributes = [
        'class="anki-field-list anki-component__list anki-collection"',
        "data-anki-list",
        "data-anki-collection",
        'data-anki-field="{}"'.format(html.escape(field_name, quote=True)),
        'data-collection-id="{}"'.format(html.escape(component["id"], quote=True)),
        'data-row-separator="{}"'.format(row_separator),
        'data-column-separator="{}"'.format(column_separator),
        'data-column-schema="{}"'.format(schema),
        'data-show-columns="{}"'.format(visible_columns),
        'data-selection-mode="{}"'.format(selection["mode"]),
        'data-order-mode="{}"'.format(
            "column" if isinstance(order, dict) else order
        ),
        'data-item-style="collection"',
        'data-display-mode="{}"'.format(component["display_mode"]),
        'data-overflow="{}"'.format(component["legacy_overflow"]),
        'data-item-label="Item"',
        'data-anki-action-scope="{}"'.format(html.escape(component["id"], quote=True)),
    ]
    if "count" in selection:
        attributes.append('data-selection-count="{}"'.format(selection["count"]))
    if isinstance(order, dict):
        attributes.append('data-order-by="{}"'.format(html.escape(order["by"], quote=True)))
        attributes.append('data-order-direction="{}"'.format(order["direction"]))
    if component["initial_visible"] is not None:
        attributes.append('data-initial-visible="{}"'.format(component["initial_visible"]))
        attributes.append('data-max-items="{}"'.format(component["initial_visible"]))
    if component["display_limit"] is not None:
        attributes.append('data-display-limit="{}"'.format(component["display_limit"]))
        if component["display_mode"] == "limit":
            attributes.append('data-max-items="{}"'.format(component["display_limit"]))

    heading = _repeatable_component_heading(component, "COLLECTION")
    content = (
        '<section class="anki-component anki-component--collection"' + _component_display_attributes(component) + '>'
        + heading
        + '<div ' + " ".join(attributes) + '>{{' + field_name + '}}</div>'
        + "</section>"
    )
    return _component_field_guard(field_name, content)
