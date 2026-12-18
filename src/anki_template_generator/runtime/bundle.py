"""Assemble existing runtime sources in their compatibility order."""

import json
import re

from anki_template_generator.runtime.resources import load_javascript_assets

_RUNTIME_ASSETS = load_javascript_assets()
ANKI_TEMPLATE_JS_BOOTSTRAP = _RUNTIME_ASSETS["ANKI_TEMPLATE_JS_BOOTSTRAP"]
INTERACTION_RUNTIME_JS = _RUNTIME_ASSETS["INTERACTION_RUNTIME_JS"]
FIELD_LIST_RENDERER_JS = _RUNTIME_ASSETS["FIELD_LIST_RENDERER_JS"]
HINT_COMPONENT_RUNTIME_JS = _RUNTIME_ASSETS["HINT_COMPONENT_RUNTIME_JS"]
REGEX_INPUT_RUNTIME_JS = _RUNTIME_ASSETS["REGEX_INPUT_RUNTIME_JS"]
ATTEMPT_PERSISTENCE_RUNTIME_JS = _RUNTIME_ASSETS["ATTEMPT_PERSISTENCE_RUNTIME_JS"]
TABLE_TOKENIZER_RUNTIME_JS = _RUNTIME_ASSETS["TABLE_TOKENIZER_RUNTIME_JS"]
ACTIVITY_RUNTIME_JS = _RUNTIME_ASSETS["ACTIVITY_RUNTIME_JS"]
ACTIVITY_STATE_RUNTIME_JS = _RUNTIME_ASSETS["ACTIVITY_STATE_RUNTIME_JS"]
ACTIVITY_UI_RUNTIME_JS = _RUNTIME_ASSETS["ACTIVITY_UI_RUNTIME_JS"]
SEQUENCE_PARSER_RUNTIME_JS = _RUNTIME_ASSETS["SEQUENCE_PARSER_RUNTIME_JS"]
SEQUENCE_STATE_RUNTIME_JS = _RUNTIME_ASSETS["SEQUENCE_STATE_RUNTIME_JS"]
SEQUENCE_UI_RUNTIME_JS = _RUNTIME_ASSETS["SEQUENCE_UI_RUNTIME_JS"]


def _component_javascript_source(
    javascript,
    include_field_list_renderer,
    include_interaction_runtime,
    interaction_config,
    include_hint_runtime=False,
    include_regex_input_runtime=False,
    include_activity_runtime=False,
    include_sequence_runtime=False,
):
    user_javascript = javascript if javascript and javascript.strip() else ""
    safe_javascript = re.sub(
        r"</script", r"<\\/script", user_javascript, flags=re.IGNORECASE
    )
    script_source = (
        "// ATG RUNTIME: shared public API and initialization guards.\n"
        + ANKI_TEMPLATE_JS_BOOTSTRAP
    )
    if include_interaction_runtime:
        script_source += (
            "\n// ATG RUNTIME: active section navigation and diagnostics.\n"
            + INTERACTION_RUNTIME_JS
        )
    if include_field_list_renderer:
        script_source += (
            "\n// ATG RUNTIME: repeatable and collection field rendering.\n"
            + FIELD_LIST_RENDERER_JS
        )
    if include_hint_runtime:
        script_source += (
            "\n// ATG COMPONENT: progressive Hint behavior.\n"
            + HINT_COMPONENT_RUNTIME_JS
        )
    if include_regex_input_runtime:
        script_source += (
            "\n// ATG COMPONENT: Regex Input and Answer Reveal behavior.\n"
            + REGEX_INPUT_RUNTIME_JS
        )
    if include_activity_runtime or include_sequence_runtime:
        script_source += (
            "\n// ATG RUNTIME: shared Activity attempt identity and persistence.\n"
            + ATTEMPT_PERSISTENCE_RUNTIME_JS
            + "\\n// ATG RUNTIME: shared Activity and Sequence table tokenizer.\\n"
            + TABLE_TOKENIZER_RUNTIME_JS
        )
    if include_activity_runtime:
        script_source += (
            "\n// ATG ACTIVITY: parser, attempt state, and Categorize UI.\n"
            + ACTIVITY_RUNTIME_JS
            + "\n"
            + ACTIVITY_STATE_RUNTIME_JS
            + "\n"
            + ACTIVITY_UI_RUNTIME_JS
        )
    if include_sequence_runtime:
        script_source += (
            "\n// ATG ACTIVITY: Sequence parser, ordered-list attempt state, and drag-reorder UI.\n"
            + SEQUENCE_PARSER_RUNTIME_JS
            + "\n"
            + SEQUENCE_STATE_RUNTIME_JS
            + "\n"
            + SEQUENCE_UI_RUNTIME_JS
        )
    if safe_javascript:
        script_source += (
            "\n// ATG USER JAVASCRIPT: custom behavior configured by the template author.\n"
            + "(function () {\n" + safe_javascript + "\n}).call(window);\n"
        )
    if interaction_config is not None:
        script_source += "\n// ATG CONFIGURATION: bind configured keyboard and User Actions.\n"
        serialized = json.dumps(interaction_config, ensure_ascii=True, separators=(",", ":"))
        serialized = serialized.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
        script_source += "window.AnkiTemplate.configureInteractions(" + serialized + ");\n"
    return script_source
