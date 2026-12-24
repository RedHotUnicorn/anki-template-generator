"""Renderer for the minimal answer input component."""

import html

from anki_template_generator.rendering.html import _component_field_guard


def render_regex_input_component(component):
    """Render a plain answer input and optional equivalent question prompts."""
    placeholder_value = component.get("placeholder")
    placeholder = (
        ' placeholder="' + html.escape(placeholder_value, quote=True) + '"'
        if placeholder_value is not None else ""
    )
    show_label = component.get("show_label", False)
    answer_label = html.escape(component.get("label", "Your answer"), quote=True)

    questions_markup = ""
    questions_field = component.get("questions_field")
    if questions_field:
        questions_content = component["questions_field_content"]
        separator = html.escape(questions_content["separator"], quote=True)
        field_substitution = "{{" + questions_field + "}}"
        questions_markup = (
            "{{#" + questions_field + "}}"
            '<section class="anki-regex-input__questions">'
            + (
                '<span class="anki-regex-input__caption">Question</span>'
                if show_label else ""
            )
            + '<div class="anki-field-list anki-regex-input__questions-list" '
            'data-anki-list data-anki-random-question '
            'data-anki-field="' + html.escape(questions_field, quote=True) + '" '
            'data-separator="' + separator + '" '
            'data-order="original" data-display-mode="all" '
            'data-item-style="question" data-item-label="Question"'
            + ">"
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
        + '<label class="anki-regex-input__form">'
        + (
            '<span class="anki-regex-input__caption">' + answer_label + '</span>'
            if show_label else ""
        )
        + '<input class="anki-regex-input__answer" type="text" '
        'data-anki-regex-answer' + placeholder
        + ' aria-label="' + (
            answer_label if show_label else
            html.escape(placeholder_value, quote=True) if placeholder_value else "Answer"
        ) + '" autocomplete="off" autocapitalize="off" spellcheck="false">'
        '</label></section>'
    )
    return _component_field_guard(component["field"], markup)
