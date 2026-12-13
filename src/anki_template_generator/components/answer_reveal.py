"""Renderer for the Back side of a Regex Input question/answer pair."""

import html

from anki_template_generator.rendering.html import _component_field_guard


def render_answer_reveal_component(component):
    """Show the exact question selected on Front and its shared correct answer."""
    answer_field = component["field"]
    questions_field = component["questions_field"]
    content = component["questions_field_content"]
    separator = html.escape(content["separator"], quote=True)
    storage_key = html.escape(
        "atg:qa:{}:question-index".format(component["for"]),
        quote=True,
    )
    question_markup = (
        "{{#" + questions_field + "}}"
        '<section class="anki-answer-reveal__question">'
        '<p class="anki-component__eyebrow">QUESTION</p>'
        '<div class="anki-field-list anki-answer-reveal__question-list" '
        'data-anki-list data-anki-answer-question-list '
        'data-order="original" data-display-mode="all" '
        'data-item-mode="text" data-item-style="question" '
        'data-separator="' + separator + '">'
        "{{text:" + questions_field + "}}"
        "</div></section>"
        "{{/" + questions_field + "}}"
    )
    markup = (
        '<section class="anki-component anki-component--answer-reveal" '
        'data-anki-answer-reveal '
        'data-anki-question-storage-key="' + storage_key + '">'
        + question_markup
        + '<section class="anki-answer-reveal__answer">'
        '<p class="anki-component__eyebrow">ANSWER</p>'
        '<div class="anki-answer-reveal__answer-content">{{'
        + answer_field
        + "}}</div></section></section>"
    )
    return _component_field_guard(answer_field, markup)
