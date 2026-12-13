"""Renderer for the interactive regular-expression answer component."""

import html

from anki_template_generator.rendering.html import _component_field_guard


def render_regex_input_component(component):
    """Render one answer input with an optional list of equivalent questions."""
    field_name = component["field"]
    placeholder = html.escape(component.get("placeholder", "Введите ответ"), quote=True)

    questions_markup = ""
    questions_field = component.get("questions_field")
    if questions_field:
        questions_content = component["questions_field_content"]
        separator = html.escape(questions_content["separator"], quote=True)
        questions_markup = (
            "{{#" + questions_field + "}}"
            '<section class="anki-regex-input__questions">'
            '<span class="anki-regex-input__questions-label">Вопросы</span>'
            '<div class="anki-field-list anki-regex-input__questions-list" '
            'data-anki-list data-anki-random-question data-separator="' + separator + '" '
            'data-order="original" data-display-mode="all" data-item-mode="text" '
            'data-item-style="question" data-item-label="Question">'
            "{{text:" + questions_field + "}}"
            "</div></section>"
            "{{/" + questions_field + "}}"
        )

    question_state_attribute = ""
    if questions_field and component.get("id"):
        question_state_attribute = (
            ' data-anki-question-storage-key="atg:qa:{}:question-index"'.format(
                html.escape(component["id"], quote=True)
            )
        )

    markup = (
        '<section class="anki-component anki-component--regex-input" '
        'data-anki-regex-input' + question_state_attribute + '>'
        + questions_markup
        + '<form class="anki-regex-input__form" data-anki-regex-form>'
        '<label class="anki-regex-input__label">'
        '<span class="anki-regex-input__label-text">Ответ</span>'
        '<input class="anki-regex-input__answer" type="text" '
        'data-anki-regex-answer aria-label="Ответ" placeholder="{}" '
        'autocomplete="off" spellcheck="false">'.format(placeholder)
        + '</label>'
        '<button class="anki-regex-input__button" type="submit">Проверить</button>'
        '<output class="anki-regex-input__result" data-anki-regex-result '
        'role="status" aria-live="polite"></output>'
        '</form>'
        '<span class="anki-regex-input__source" data-anki-regex-source hidden>{{{{'
        + "text:" + field_name
        + "}}}}</span></section>"
    )
    return _component_field_guard(field_name, markup)
