"""Repeatable component markup shared by list component types."""

import html
import re

from anki_template_generator.rendering.html import _component_field_guard


def _repeatable_component_markup(component, style):
    field_name = component["field"]
    field_content = component["field_content"]
    initial_visible = component["initial_visible"]
    display_limit = component["display_limit"]
    preserve_html_wrappers = (
        style == "example"
        and component["display_mode"] == "step"
        and field_content["item_mode"] == "html"
    )
    item_style = component.get("item_style", style)
    item_labels = {
        "definition": "Definition",
        "example": "Example",
        "mnemonic": "Mnemonic",
    }
    attributes = [
        'class="anki-field-list anki-component__list"',
        "data-anki-list",
        'data-separator="{}"'.format(html.escape(field_content["separator"], quote=True)),
        'data-display-mode="{}"'.format(component["display_mode"]),
        'data-overflow="{}"'.format(component["legacy_overflow"]),
        'data-item-style="{}"'.format(item_style),
        'data-item-mode="{}"'.format(field_content["item_mode"]),
        'data-order="{}"'.format(component["order"]),
        'data-item-label="{}"'.format(item_labels[style]),
        'data-anki-action-scope="{}"'.format(
            html.escape(component["action_scope"], quote=True)
        ),
    ]
    if preserve_html_wrappers:
        attributes.append('data-preserve-html-wrappers="true"')
    if initial_visible is not None:
        attributes.append('data-initial-visible="{}"'.format(initial_visible))
        attributes.append('data-max-items="{}"'.format(initial_visible))
    if display_limit is not None:
        attributes.append('data-display-limit="{}"'.format(display_limit))
        if component["display_mode"] == "limit":
            attributes.append('data-max-items="{}"'.format(display_limit))
    return '<div ' + " ".join(attributes) + '>{{' + field_name + '}}</div>'


def _repeatable_component_heading(component, component_type, legacy=None):
    if legacy:
        eyebrow, default_label = legacy
        return (
            '<p class="anki-component__eyebrow">{}</p>'
            '<div class="anki-component__title-row">'
            '<h2 class="anki-component__title">{}</h2></div>'.format(
                eyebrow, html.escape(component.get("label", default_label))
            )
        )
    field_label = component.get("label")
    if not field_label:
        field_label = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", component["field"])
        field_label = re.sub(r"[_-]+", " ", field_label)
    return (
        '<div class="anki-component__heading">'
        '<p class="anki-component__eyebrow">{}</p>'
        '<h2 class="anki-component__title">{}</h2></div>'.format(
            component_type, html.escape(field_label)
        )
    )


def render_definition_list_component(component, *, legacy_heading=False):
    content = (
        '<section class="anki-component anki-component--definition-list">'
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
        '<section class="anki-component anki-component--example-list">'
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
        '<aside class="anki-component anki-component--mnemonic">'
        + _repeatable_component_heading(
            component,
            "HINT",
            ("MEMORY", "Mnemonics") if legacy_heading else None,
        )
        + _repeatable_component_markup(component, "mnemonic")
        + "</aside>"
    )
    return _component_field_guard(component["field"], content)
