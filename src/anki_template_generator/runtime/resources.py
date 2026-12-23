"""Load CSS and JavaScript assets bundled with this source package."""

import re
from importlib.resources import files


_PACKAGE = "anki_template_generator"
_CARD_SCOPE_TOKEN = "__ATG_CARD_SCOPE__"
_CARD_SCOPE_CLASS_RE = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")


def _scoped_css(css, scope_class=None):
    """Resolve the card-root placeholder in a bundled stylesheet."""
    if scope_class is None:
        selector = ".anki-component-card"
    else:
        if not isinstance(scope_class, str) or not _CARD_SCOPE_CLASS_RE.fullmatch(scope_class):
            raise ValueError("Invalid Component Mode CSS scope class")
        selector = ".anki-component-card." + scope_class
    if _CARD_SCOPE_TOKEN not in css:
        raise RuntimeError("Bundled Component Mode CSS is missing its scope placeholder")
    return css.replace(_CARD_SCOPE_TOKEN, selector)


JAVASCRIPT_ASSETS = (
    ("ANKI_TEMPLATE_JS_BOOTSTRAP", ("assets", "runtime", "bootstrap.js")),
    ("INTERACTION_RUNTIME_JS", ("assets", "runtime", "interactions.js")),
    ("FIELD_LIST_RENDERER_JS", ("assets", "runtime", "repeatable.js")),
    ("HINT_COMPONENT_RUNTIME_JS", ("assets", "runtime", "hint.js")),
    ("REGEX_INPUT_RUNTIME_JS", ("assets", "runtime", "regex_input.js")),
    ("ATTEMPT_PERSISTENCE_RUNTIME_JS", ("assets", "runtime", "attempt_persistence.js")),
    ("TABLE_TOKENIZER_RUNTIME_JS", ("assets", "runtime", "table_tokenizer.js")),
    ("ACTIVITY_RUNTIME_JS", ("assets", "runtime", "activity.js")),
    ("ACTIVITY_STATE_RUNTIME_JS", ("assets", "runtime", "activity_state.js")),
    ("ACTIVITY_UI_RUNTIME_JS", ("assets", "runtime", "activity_ui.js")),
    ("SEQUENCE_PARSER_RUNTIME_JS", ("assets", "runtime", "sequence.js")),
    ("SEQUENCE_STATE_RUNTIME_JS", ("assets", "runtime", "sequence_state.js")),
    ("SEQUENCE_UI_RUNTIME_JS", ("assets", "runtime", "sequence_ui.js")),
)

LEXICOGRAPHIC_CSS_ASSETS = (
    ("assets", "themes", "editorial", "lexicographic-shell.css"),
    ("assets", "themes", "editorial", "lexicographic-sections.css"),
    ("assets", "themes", "editorial", "lexicographic-controls.css"),
    ("assets", "themes", "editorial", "lexicographic-content.css"),
    ("assets", "themes", "editorial", "lexicographic-responsive.css"),
)

EDITORIAL_CSS_ASSETS = (
    ("assets", "themes", "editorial", "base.css"),
    ("assets", "themes", "editorial", "components.css"),
    ("assets", "themes", "editorial", "repeatable.css"),
    ("assets", "themes", "editorial", "responsive.css"),
    ("assets", "themes", "editorial", "components-metadata.css"),
    ("assets", "themes", "editorial", "night-mode.css"),
    ("assets", "themes", "editorial", "rich-content.css"),
    *LEXICOGRAPHIC_CSS_ASSETS,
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


def load_hint_css(scope_class=None):
    """Return card-scoped styles used only by templates containing a Hint component."""
    css = _read_asset(("assets", "themes", "editorial", "hint.css"))
    return _scoped_css(css, scope_class)


def load_reveal_v4_css(scope_class=None):
    """Return the standalone Editorial reference styles for v4 Reveal."""
    css = _read_asset(("assets", "themes", "editorial", "reveal-v4.css"))
    return _scoped_css(css, scope_class)


def load_regex_input_css(scope_class=None):
    """Return card-scoped styles used only by templates containing Regex Input."""
    css = _read_asset(("assets", "themes", "editorial", "regex-input.css"))
    return _scoped_css(css, scope_class)


def load_editorial_css(scope_class=None):
    """Return the Editorial stylesheet, scoped to one generated card template."""
    css = "".join(_read_asset(parts) for parts in EDITORIAL_CSS_ASSETS)
    return _scoped_css(css, scope_class)


def load_activity_css(scope_class=None):
    """Return card-scoped styles used only by Categorize Activity."""
    css = _read_asset(("assets", "themes", "editorial", "activity.css"))
    return _scoped_css(css, scope_class)


def load_sequence_css(scope_class=None):
    """Return card-scoped styles used only by Sequence Activity."""
    css = _read_asset(("assets", "themes", "editorial", "sequence.css"))
    return _scoped_css(css, scope_class)


def load_collection_css(scope_class=None):
    """Return card-scoped styles used only by templates containing Collection."""
    css = _read_asset(("assets", "themes", "editorial", "collection.css"))
    return _scoped_css(css, scope_class)
