"""Renderer for progressive, multi-level hints."""

import html

from anki_template_generator.rendering.html import _component_field_guard


def render_hint_component(component):
    """Render a button that reveals the field's delimited hint levels."""
    field_name = component["field"]
    field_content = component["field_content"]
    placeholder = component.get("placeholder", "?")
    behavior = component.get("behavior", "stop")
    markup = (
        '<section class="anki-component anki-component--hint" '
        'data-anki-hint '
        'data-separator="{}" '
        'data-behavior="{}" '
        'data-order="{}" '
        'data-placeholder="{}">'
        '<button type="button" class="anki-hint__button" '
        'data-anki-hint-next aria-label="Reveal next hint">'
        '<span class="anki-hint__value" data-anki-hint-value>{}</span>'
        '<span class="anki-hint__level" data-anki-hint-level '
        'role="status" aria-live="polite">0 / 0</span>'
        '</button>'
        '<span class="anki-hint__source" data-anki-hint-source hidden>{{{{'
        + 'text:' + field_name
        + '}}}}</span></section>'
    ).format(
        html.escape(field_content["separator"], quote=True),
        html.escape(behavior, quote=True),
        html.escape(component["order"], quote=True),
        html.escape(placeholder, quote=True),
        html.escape(placeholder),
    )
    return _component_field_guard(field_name, markup)
