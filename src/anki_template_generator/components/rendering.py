"""Render shared Component Mode page elements."""

import html

from anki_template_generator.components.registry import COMPONENT_REGISTRY


def render_component_for_side(component, side):
    definition = COMPONENT_REGISTRY[component["type"]]
    if side == "front" and definition.repeatable:
        return definition.renderer(component, legacy_heading=True)
    return definition.renderer(component)


def render_component_header(header):
    if not header["enabled"] or not header["items"]:
        return ""
    rendered_items = []
    for item in header["items"]:
        classes = [
            "anki-component-header__item",
            "anki-component-header__item--" + item["position"],
        ]
        if item.get("style"):
            classes.append("anki-component-header__item--" + item["style"])
        class_attribute = html.escape(" ".join(classes), quote=True)
        if item["type"] == "text":
            rendered_items.append(
                '<span class="{}">{}</span>'.format(
                    class_attribute, html.escape(item["text"])
                )
            )
        else:
            field_name = item["field"]
            rendered_items.append(
                "{{#" + field_name + '}}<span class="' + class_attribute + '">{{'
                + field_name + "}}</span>{{/" + field_name + "}}"
            )
    return (
        '<header class="anki-component-header" aria-label="Card metadata">'
        + "".join(rendered_items)
        + "</header>"
    )


