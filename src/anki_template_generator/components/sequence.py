"""Render the paired Sequence Activity components."""
import html
import json

from anki_template_generator.rendering.html import _component_field_guard


def _sequence_config(component):
    return {
        "id": component["id"],
        "field": component["field"],
        "position_column": component["position_column"],
        "value_column": component["value_column"],
        "field_content": component["field_content"],
    }


def _render_sequence(component, reveal=False):
    config = _sequence_config(component)
    config_attribute = html.escape(
        json.dumps(config, ensure_ascii=True, separators=(",", ":")),
        quote=True,
    )
    if reveal:
        section_class = "anki-component anki-component--sequence-reveal"
        marker = "data-atg-sequence-reveal"
        mount_label = "Sequence results"
    else:
        section_class = "anki-component anki-component--sequence"
        marker = "data-atg-sequence"
        mount_label = "Sequence Activity"

    field_name = component["field"]
    markup = (
        '<section class="{}" {} data-atg-sequence-config="{}">'.format(
            section_class, marker, config_attribute
        )
        + '<textarea hidden data-atg-sequence-field="{}">{{{{text:{}}}}}</textarea>'.format(
            html.escape(field_name, quote=True), field_name
        )
        + '<textarea hidden data-atg-sequence-card-type>{{Card}}</textarea>'
        + '<div class="atg-sequence" data-atg-sequence-mount role="region" '
        + 'aria-label="{}"></div>'.format(html.escape(mount_label, quote=True))
        + "</section>"
    )
    return _component_field_guard(field_name, markup)


def render_sequence_component(component):
    """Render the Front-side ordered-list exercise."""
    return _render_sequence(component)


def render_sequence_reveal_component(component):
    """Render the Back-side evaluation for its paired Sequence component."""
    return _render_sequence(component["sequence_config"], reveal=True)
