"""Small HTML helpers shared by template renderers."""


def _component_field_guard(field_name, markup):
    return "{{#" + field_name + "}}" + markup + "{{/" + field_name + "}}"
