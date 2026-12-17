"""Renderer for complete Anki field contents."""

import html

from anki_template_generator.rendering.html import _component_field_guard


def _readable_field_label(field_name):
    normalized = field_name.replace("_", " ").replace("-", " ")
    label = []
    for index, character in enumerate(normalized):
        if (
            index
            and character.isupper()
            and (normalized[index - 1].islower() or normalized[index - 1].isdigit())
        ):
            label.append(" ")
        label.append(character)
    return "".join(label)


def render_rich_content_component(component):
    field_name = component["field"]
    label = component.get("label") or _readable_field_label(field_name)
    show_label = "true" if component.get("show_label", False) else "false"
    attributes = (
        ' data-atg-field="' + html.escape(field_name, quote=True) + '"'
        ' data-atg-component-type="rich_content"'
        ' data-atg-show-label="' + show_label + '"'
    )
    markup = (
        '<section class="anki-component anki-component--rich-content"' + attributes + '>'
        '<div class="anki-component__heading">'
        '<p class="anki-component__eyebrow">CONTENT</p>'
        '<h2 class="anki-component__title">'
        + html.escape(label)
        + '</h2></div><div class="anki-rich-content">{{'
        + field_name
        + "}}</div></section>"
    )
    return _component_field_guard(field_name, markup)
