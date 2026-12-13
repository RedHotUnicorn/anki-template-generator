"""Renderer for Back-side answer feedback and the selected question."""

import html

from anki_template_generator.rendering.html import _component_field_guard


def render_answer_reveal_component(component):
    """Check the Front answer and mark the Term on Back."""
    regex_field = component["regex_field"]
    questions_field = component["questions_field"]
    content = component["questions_field_content"]
    separator = html.escape(content["separator"], quote=True)
    item_mode = content["item_mode"]
    field_substitution = (
        "{{text:" + questions_field + "}}"
        if item_mode == "text"
        else "{{" + questions_field + "}}"
    )
    preserve_html = (
        ' data-preserve-html-wrappers="true"' if item_mode == "html" else ""
    )
    component_id = html.escape(component["for"], quote=True)
    question_markup = (
        "{{#" + questions_field + "}}"
        '<section class="anki-answer-reveal__question">'
        '<div class="anki-field-list anki-answer-reveal__question-list" '
        'data-anki-list data-anki-answer-question-list '
        'data-order="original" data-display-mode="all" '
        'data-item-mode="' + item_mode + '" data-item-style="question" '
        'data-separator="' + separator + '"'
        + preserve_html + ">"
        + field_substitution
        + "</div></section>"
        "{{/" + questions_field + "}}"
    )
    markup = (
        '<section class="anki-component anki-component--answer-reveal" '
        'data-anki-answer-reveal '
        'data-anki-question-storage-key="atg:qa:' + component_id + ':question-index" '
        'data-anki-answer-storage-key="atg:qa:' + component_id + ':answer">'
        + question_markup
        + '<span class="anki-answer-reveal__pattern" data-anki-answer-pattern hidden>{{text:'
        + regex_field
        + '}}</span>'
        '<output class="anki-answer-reveal__result" data-anki-answer-result '
        'role="status" aria-live="polite"></output>'
        "</section>"
    )
    return _component_field_guard(regex_field, markup)
