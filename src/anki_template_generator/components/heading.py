"""Shared markup helpers for component section headings."""

import html
import re


def component_heading_copy(
    component, eyebrow, *, default_label=None, fallback_to_field=False
):
    """Render a role marker, optional display label, and optional Anki field name."""
    field_name = component["field"]
    label_is_explicit = "label" in component
    field_label = component.get("label")
    if isinstance(field_label, str):
        field_label = field_label.strip() or None

    if field_label is None and not label_is_explicit:
        field_label = default_label

    generated_from_field = False
    if field_label is None and not label_is_explicit and fallback_to_field:
        field_label = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", field_name)
        field_label = re.sub(r"[_-]+", " ", field_label)
        generated_from_field = True

    title_markup = ""
    if field_label:
        title_markup = (
            '<h2 class="anki-component__title">'
            + html.escape(field_label)
            + "</h2>"
        )

    field_name_markup = ""
    if (
        component.get("show_field_name", False)
        and not generated_from_field
        and (not field_label or field_label.casefold() != field_name.casefold())
    ):
        field_name_class = "anki-component__field-name"
        if not field_label:
            field_name_class += " anki-component__field-name--standalone"
        field_name_markup = (
            '<span class="' + field_name_class + '">'
            + html.escape(field_name)
            + "</span>"
        )

    return (
        '<div class="anki-component__heading-copy">'
        '<p class="anki-component__eyebrow">'
        + html.escape(eyebrow)
        + "</p>"
        + title_markup
        + field_name_markup
        + "</div>"
    )
