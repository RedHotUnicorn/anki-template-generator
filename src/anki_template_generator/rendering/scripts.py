"""Inline generated runtime code in Anki card templates."""

import re

from anki_template_generator.runtime.bundle import _component_javascript_source
from anki_template_generator.rendering.source_config import render_html_comment


def _inline_javascript(
    template,
    javascript,
    include_field_list_renderer=False,
    include_interaction_runtime=False,
    interaction_config=None,
    include_hint_runtime=False,
    include_regex_input_runtime=False,
    include_activity_runtime=False,
    include_sequence_runtime=False,
):
    user_javascript = javascript if javascript and javascript.strip() else ""
    if (
        not include_field_list_renderer
        and not include_interaction_runtime
        and not include_hint_runtime
        and not include_regex_input_runtime
        and not include_activity_runtime
        and not include_sequence_runtime
        and not user_javascript
        and interaction_config is None
    ):
        return template

    script_source = _component_javascript_source(
        javascript,
        include_field_list_renderer,
        include_interaction_runtime,
        interaction_config,
        include_hint_runtime,
        include_regex_input_runtime,
        include_activity_runtime,
        include_sequence_runtime,
    )
    runtime_details = ["Bundled runtime code runs once for this card template."]
    if include_interaction_runtime:
        runtime_details.append("Interaction and diagnostics runtime.")
    if include_field_list_renderer:
        runtime_details.append("Repeatable and collection list rendering.")
    if include_hint_runtime:
        runtime_details.append("Progressive Hint component.")
    if include_regex_input_runtime:
        runtime_details.append("Regex Input and Answer Reveal components.")
    if include_activity_runtime:
        runtime_details.append("Activity parser, attempt state, and Categorize UI.")
    if include_sequence_runtime:
        runtime_details.append("Sequence parser, ordered-list attempt state, and drag-reorder UI.")
    if user_javascript:
        runtime_details.append("User-authored JavaScript runs after built-in APIs.")
    script_comment = render_html_comment("JAVASCRIPT RUNTIME", runtime_details)
    script = script_comment + """\n<script>
(function (script) {
  if (!script || script.getAttribute("data-atg-initialized") === "true") return;
  script.setAttribute("data-atg-initialized", "true");

""" + script_source + """
})(document.currentScript);
</script>
"""
    body_match = list(re.finditer(r"</body\s*>", template, flags=re.IGNORECASE))
    html_match = list(re.finditer(r"</html\s*>", template, flags=re.IGNORECASE))
    insertion = body_match[-1] if body_match else html_match[-1] if html_match else None
    if insertion:
        return template[:insertion.start()] + script + template[insertion.start():]
    return template + ("\n" if template and not template.endswith("\n") else "") + script
