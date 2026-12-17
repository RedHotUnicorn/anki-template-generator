"""Term component markup."""

import html

from anki_template_generator.rendering.html import _component_field_guard


def render_term_component(component):
    field_name = component["field"]
    appearance = component.get("appearance", "default")
    appearance_class = " anki-component--term-compact" if appearance == "compact" else ""
    font_size = component.get("font_size", "medium" if appearance == "compact" else "large")
    show_label = "true" if component.get("show_label", False) else "false"
    label = html.escape(component.get("label", "TERM"))
    attributes = (
        ' data-atg-field="' + html.escape(field_name, quote=True) + '"'
        ' data-atg-component-type="term"'
        ' data-atg-show-label="' + show_label + '"'
        ' data-atg-font-size="' + html.escape(font_size, quote=True) + '"'
    )
    markup = (
        '<header class="anki-component anki-component--term' + appearance_class + '"' + attributes + '>'
        '<p class="anki-component__eyebrow">' + label + '</p>'
        '<h1>{{' + field_name + "}}</h1></header>"
    )
    return _component_field_guard(field_name, markup)
