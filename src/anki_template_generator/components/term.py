"""Term component markup."""

from anki_template_generator.rendering.html import _component_field_guard


def render_term_component(component):
    field_name = component["field"]
    appearance = component.get("appearance", "default")
    appearance_class = " anki-component--term-compact" if appearance == "compact" else ""
    markup = (
        '<header class="anki-component anki-component--term' + appearance_class + '">'
        '<p class="anki-component__eyebrow">TERM</p>'
        '<h1>{{' + field_name + "}}</h1></header>"
    )
    return _component_field_guard(field_name, markup)
