"""Renderer for the minimal answer input component."""

import html

from anki_template_generator.rendering.html import _component_field_guard


def render_regex_input_component(component):
    """Render a plain answer input and optional equivalent question prompts."""
    placeholder = html.escape(component.get("placeholder", "Введите ответ"), quote=True)

    questions_markup = ""
    questions_field = component.get("questions_field")
    if questions_field:
        questions_content = component["questions_field_content"]
        separator = html.escape(questions_content["separator"], quote=True)
        item_mode = questions_content["item_mode"]
        field_substitution = (
            "{{text:" + questions_field + "}}"
            if item_mode == "text"
            else "{{" + questions_field + "}}"
        )
        preserve_html = (
            ' data-preserve-html-wrappers="true"' if item_mode == "html" else ""
        )
        questions_markup = (
            "{{#" + questions_field + "}}"
            '<section class="anki-regex-input__questions">'
            '<div class="anki-field-list anki-regex-input__questions-list" '
            'data-anki-list data-anki-random-question data-separator="' + separator + '" '
            'data-order="original" data-display-mode="all" data-item-mode="' + item_mode + '" '
            'data-item-style="question" data-item-label="Question"'
            + preserve_html + ">"
            + field_substitution
            + "</div></section>"
            "{{/" + questions_field + "}}"
        )

    state_attributes = ""
    if component.get("id"):
        component_id = html.escape(component["id"], quote=True)
        state_attributes = (
            ' data-anki-question-storage-key="atg:qa:{}:question-index"'.format(component_id)
            + ' data-anki-answer-storage-key="atg:qa:{}:answer"'.format(component_id)
        )

    markup = (
        '<section class="anki-component anki-component--regex-input" '
        'data-anki-regex-input' + state_attributes + '>'
        + questions_markup
        + '<div class="anki-regex-input__form">'
        '<input class="anki-regex-input__answer" type="text" '
        'data-anki-regex-answer aria-label="Ответ" placeholder="' + placeholder + '" '
        'autocomplete="off" autocapitalize="off" spellcheck="false">'
        '</div></section>'
    )
    return _component_field_guard(component["field"], markup)
