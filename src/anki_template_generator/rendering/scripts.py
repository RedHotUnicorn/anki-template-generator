"""Inline generated runtime code in Anki card templates."""

import re

from anki_template_generator.runtime.bundle import _component_javascript_source


def _inline_javascript(
    template,
    javascript,
    include_field_list_renderer=False,
    include_interaction_runtime=False,
    interaction_config=None,
    include_hint_runtime=False,
    include_regex_input_runtime=False,
):
    user_javascript = javascript if javascript and javascript.strip() else ""
    if not include_field_list_renderer and not include_interaction_runtime and not include_hint_runtime and not include_regex_input_runtime and not user_javascript and interaction_config is None:
        return template

    script_source = _component_javascript_source(
        javascript,
        include_field_list_renderer,
        include_interaction_runtime,
        interaction_config,
        include_hint_runtime,
        include_regex_input_runtime,
    )
    script = """<script>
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
