"""Renderer for Anki's native Cloze template filter."""


def render_cloze_component(component):
    """Render the native Anki cloze filter for the configured field."""
    return "{{cloze:" + component["field"] + "}}"
