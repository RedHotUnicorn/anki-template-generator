"""Renderer for the interactive regular-expression answer component."""

import html

from anki_template_generator.rendering.html import _component_field_guard


def render_regex_input_component(component):
    """Render an answer input backed by a separate Anki regex field."""
    field_name = component["field"]
    placeholder = html.escape(component.get("placeholder", "Введите ответ"), quote=True)
    markup = (
        '<section class="anki-component anki-component--regex-input" '
        'data-anki-regex-input>'
        '<form class="anki-regex-input__form" data-anki-regex-form>'
        '<label class="anki-regex-input__label">'
        '<span class="anki-regex-input__label-text">Ответ</span>'
        '<input class="anki-regex-input__answer" type="text" '
        'data-anki-regex-answer aria-label="Ответ" placeholder="{}" '
        'autocomplete="off" spellcheck="false">'
        '</label>'
        '<button class="anki-regex-input__button" type="submit">Проверить</button>'
        '<output class="anki-regex-input__result" data-anki-regex-result '
        'role="status" aria-live="polite"></output>'
        '</form>'
        '<span class="anki-regex-input__source" data-anki-regex-source hidden>{{{{'
        + "text:" + field_name
        + "}}}}</span></section>"
    ).format(placeholder)
    return _component_field_guard(field_name, markup)
