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


def _component_javascript_source(
    javascript,
    include_field_list_renderer,
    include_interaction_runtime,
    interaction_config,
    include_hint_runtime=False,
    include_regex_input_runtime=False,
):
    user_javascript = javascript if javascript and javascript.strip() else ""
    safe_javascript = re.sub(
        r"</script", r"<\\/script", user_javascript, flags=re.IGNORECASE
    )
    script_source = ANKI_TEMPLATE_JS_BOOTSTRAP
    if include_interaction_runtime:
        script_source += INTERACTION_RUNTIME_JS
    if include_field_list_renderer:
        script_source += FIELD_LIST_RENDERER_JS
    if include_hint_runtime:
        script_source += HINT_COMPONENT_RUNTIME_JS
    if include_regex_input_runtime:
        script_source += REGEX_INPUT_RUNTIME_JS
    if safe_javascript:
        script_source += "(function () {\n" + safe_javascript + "\n}).call(window);\n"
    if interaction_config is not None:
        serialized = json.dumps(interaction_config, ensure_ascii=True, separators=(",", ":"))
        serialized = serialized.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
        script_source += "window.AnkiTemplate.configureInteractions(" + serialized + ");\n"
    return script_source
