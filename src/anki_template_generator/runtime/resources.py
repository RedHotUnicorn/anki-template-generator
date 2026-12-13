"""Load CSS and JavaScript assets bundled with this source package."""

from importlib.resources import files


_PACKAGE = "anki_template_generator"

JAVASCRIPT_ASSETS = (
    ("ANKI_TEMPLATE_JS_BOOTSTRAP", ("assets", "runtime", "bootstrap.js")),
    ("INTERACTION_RUNTIME_JS", ("assets", "runtime", "interactions.js")),
    ("FIELD_LIST_RENDERER_JS", ("assets", "runtime", "repeatable.js")),
    ("HINT_COMPONENT_RUNTIME_JS", ("assets", "runtime", "hint.js")),
    ("REGEX_INPUT_RUNTIME_JS", ("assets", "runtime", "regex_input.js")),
)

EDITORIAL_CSS_ASSETS = (
    ("assets", "themes", "editorial", "base.css"),
    ("assets", "themes", "editorial", "components.css"),
    ("assets", "themes", "editorial", "repeatable.css"),
    ("assets", "themes", "editorial", "responsive.css"),
    ("assets", "themes", "editorial", "components-metadata.css"),
    ("assets", "themes", "editorial", "night-mode.css"),
    ("assets", "themes", "editorial", "rich-content.css"),
)


def _read_asset(parts):
    """Read package data as UTF-8 without newline translation."""
    resource = files(_PACKAGE).joinpath(*parts)
    return resource.read_bytes().decode("utf-8")


def load_javascript_assets():
    """Return runtime sources in their established initialization order."""
    return {
        name: _read_asset(parts)
        for name, parts in JAVASCRIPT_ASSETS
    }

def load_hint_css():
    """Return styles used only by templates containing a Hint component."""
    return _read_asset(("assets", "themes", "editorial", "hint.css"))




def load_regex_input_css():
    """Return styles used only by templates containing Regex Input."""
    return _read_asset(("assets", "themes", "editorial", "regex-input.css"))


def load_editorial_css():
    """Return the Editorial stylesheet in its established rule order."""
    return "".join(_read_asset(parts) for parts in EDITORIAL_CSS_ASSETS)
