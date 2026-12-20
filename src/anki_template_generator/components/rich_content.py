"""Renderer for complete Anki field contents."""

import html

from anki_template_generator.components.heading import component_heading_copy
from anki_template_generator.rendering.html import _component_field_guard


def render_rich_content_component(component):
    field_name = component["field"]
    label_is_explicit = "label" in component
    label = component.get("label")
    has_heading_text = (
        not label_is_explicit
        or bool(isinstance(label, str) and label.strip())
        or bool(component.get("show_field_name", False))
    )
    show_label = (
        "true"
        if component.get("show_label", False) and has_heading_text
        else "false"
    )
    attributes = (
        ' data-atg-field="' + html.escape(field_name, quote=True) + '"'
        ' data-atg-component-type="rich_content"'
        ' data-atg-show-label="' + show_label + '"'
    )
    markup = (
        '<section class="anki-component anki-component--rich-content"' + attributes + '>'
        '<div class="anki-component__heading">'
        + component_heading_copy(
            component, "CONTENT", fallback_to_field=True
        )
        + '</div><div class="anki-rich-content">{{'
        + field_name
        + "}}</div></section>"
    )
    return _component_field_guard(field_name, markup)
