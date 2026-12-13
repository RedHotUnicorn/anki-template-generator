#!/usr/bin/env python3

"""Compatibility entry point for source-checkout and legacy imports."""

import json
import sys
from pathlib import Path

_SOURCE_PACKAGE = Path(__file__).resolve().parent / "src"
if _SOURCE_PACKAGE.is_dir():
    sys.path.insert(0, str(_SOURCE_PACKAGE))

from anki_template_generator.cli import main
from anki_template_generator.component_mode.generator import generate_component_template
from anki_template_generator.components.registry import (
    COMPONENT_LIST_TYPES,
    COMPONENT_REGISTRY,
    COMPONENT_RENDERERS,
    COMPONENT_TYPES,
)
from anki_template_generator.components.rendering import (
    render_component_for_side,
    render_component_header,
)
from anki_template_generator.components.repeatable import (
    _repeatable_component_heading,
    _repeatable_component_markup,
    render_definition_list_component,
    render_example_list_component,
    render_mnemonic_component,
)
from anki_template_generator.components.term import render_term_component
from anki_template_generator.config.common import (
    COMPONENT_SCHEMA_VERSION,
    SCHEMA_VERSION,
    must_mapping,
    must_string,
)
from anki_template_generator.config.component import validate_component_config
from anki_template_generator.config.custom_html import validate_custom_html_config
from anki_template_generator.custom_html.generator import generate_custom_html
from anki_template_generator.custom_html.resources import _read_custom_template_resource
from anki_template_generator.custom_html.validation import (
    CUSTOM_HTML_FILTERS,
    CUSTOM_HTML_SPECIAL_FIELDS,
    CUSTOM_HTML_TOKEN_RE,
    CUSTOM_HTML_TTS_RE,
    validate_custom_html,
)
from anki_template_generator.rendering.html import _component_field_guard
from anki_template_generator.rendering.scripts import _inline_javascript
from anki_template_generator.runtime.bundle import (
    ANKI_TEMPLATE_JS_BOOTSTRAP,
    FIELD_LIST_RENDERER_JS,
    INTERACTION_RUNTIME_JS,
    HINT_COMPONENT_RUNTIME_JS,
    _component_javascript_source,
)
from anki_template_generator.runtime.resources import load_editorial_css

COMPONENT_EDITORIAL_CSS = load_editorial_css()


if __name__ == "__main__":
    try:
        main()
    except (ValueError, json.JSONDecodeError, OSError) as error:
        print("Error: {}".format(error), file=sys.stderr)
        raise SystemExit(1)
