"""Render the paired Categorize Activity components."""
import html
import json

from anki_template_generator.rendering.html import _component_field_guard


def _activity_config(component):
    return {
        "id": component["id"],
        "facts_field": component["facts_field"],
        "source": component["source"],
        "target": component["target"],
        "direction": component["direction"],
        "selection": component["selection"],
        "item_label": (
            component["source"]["label"]
            if component["direction"] == "source_to_target"
            else component["target"]["label"]
        ),
        "group_label": (
            component["target"]["label"]
            if component["direction"] == "source_to_target"
            else component["source"]["label"]
        ),
    }


def _field_carriers(component):
    fields = [component["facts_field"]]
    dimension_fields = set()
    for side in ("source", "target"):
        dimension_field = component[side].get("dimension_field")
        if dimension_field:
            dimension_fields.add(dimension_field)
        for option in ("dimension_field", "distractors_field"):
            field_name = component[side].get(option)
            if field_name and field_name not in fields:
                fields.append(field_name)

    carriers = []
    for field_name in fields:
        field_template = (
            "{{" + field_name + "}}"
            if field_name in dimension_fields
            else "{{text:" + field_name + "}}"
        )
        carriers.append(
            '<textarea hidden data-atg-activity-field="{}">{}</textarea>'.format(
                html.escape(field_name, quote=True), field_template
            )
        )
    carriers.append(
        '<textarea hidden data-atg-activity-card-type>{{Card}}</textarea>'
    )
    return "\n".join(carriers)


def _render_activity(component, reveal=False):
    activity_config = _activity_config(component)
    config_attribute = html.escape(
        json.dumps(activity_config, ensure_ascii=True, separators=(",", ":")),
        quote=True,
    )
    if reveal:
        section_class = "anki-component anki-component--categorize-reveal"
        marker = "data-atg-categorize-reveal"
        mount_label = "Activity results"
    else:
        section_class = "anki-component anki-component--categorize"
        marker = "data-atg-categorize"
        mount_label = "Categorize Activity"

    markup = (
        '<section class="{}" {} data-atg-activity-config="{}">'.format(
            section_class, marker, config_attribute
        )
        + _field_carriers(component)
        + '<div class="atg-activity" data-atg-activity-mount role="region" '
        + 'aria-label="{}"></div>'.format(html.escape(mount_label, quote=True))
        + "</section>"
    )
    return _component_field_guard(component["facts_field"], markup)


def render_categorize_component(component):
    """Render the Front-side question-and-answer-pool Activity."""
    return _render_activity(component)


def render_categorize_reveal_component(component):
    """Render the Back-side final evaluation of the paired Activity."""
    return _render_activity(component["activity_config"], reveal=True)
