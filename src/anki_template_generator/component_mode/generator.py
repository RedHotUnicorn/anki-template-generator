"""Orchestration for Component Mode output."""

import hashlib
import json
from pathlib import Path

from anki_template_generator.components.registry import COMPONENT_REGISTRY
from anki_template_generator.components.rendering import (
    render_component_for_side,
    render_component_header,
)
from anki_template_generator.config.component import validate_component_config
from anki_template_generator.custom_html.resources import _read_custom_template_resource
from anki_template_generator.packaging import write_template_files
from anki_template_generator.rendering.scripts import _inline_javascript
from anki_template_generator.runtime.bundle import _component_javascript_source
from anki_template_generator.runtime.resources import (
    load_editorial_css,
    load_hint_css,
    load_regex_input_css,
    load_activity_css,
    load_sequence_css,
    load_collection_css,
)
from anki_template_generator.rendering.source_config import (
    annotate_generated_template,
    render_html_comment,
)


def _component_card_scope_class(config):
    """Return a stable, content-derived CSS namespace for this card template."""
    canonical_config = json.dumps(
        config, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    digest = hashlib.sha256(canonical_config.encode("utf-8")).hexdigest()[:16]
    return "atg-scope-" + digest


def generate_component_template(config, output_root, config_path=None):
    (
        field_names,
        front_components,
        back_components,
        header,
        interaction,
    ) = validate_component_config(config)
    user_javascript = None
    if config.get("javascript") is not None:
        if config_path is None:
            raise ValueError("'config_path' is required when Component Mode uses 'javascript'")
        user_javascript = _read_custom_template_resource(
            Path(config_path), Path(config["javascript"])
        )

    def render_components(components, side):
        rendered = []
        for index, component in enumerate(components, start=1):
            component_type = component["type"]
            field_name = component.get("field")
            details = ["Side: {}".format(side), "Position: {}".format(index)]
            if field_name:
                details.append("Field: {}".format(field_name))
            if component.get("id"):
                details.append("ID: {}".format(component["id"]))
            rendered.append(
                render_html_comment(
                    "COMPONENT: {}".format(component_type.upper()),
                    details,
                )
            )
            rendered.append(render_component_for_side(component, side))
        return "\n\n".join(rendered)

    front_markup = render_components(front_components, "front")
    back_markup = render_components(back_components, "back")
    scope_class = _component_card_scope_class(config)
    local_config_markup = ""
    if "local_config" in config:
        local_config_field = config["local_config"]["field"]
        local_config_markup = (
            '<textarea data-atg-local-config hidden>{{text:'
            + local_config_field
            + "}}</textarea>\n"
        )

    def render_page_header(side):
        if side not in header["show_on"]:
            return ""
        markup = render_component_header(header)
        if not markup:
            return ""
        return (
            render_html_comment(
                "CARD METADATA HEADER",
                ["Optional metadata fields and fixed labels for the {} side.".format(side)],
            )
            + "\n"
            + markup
        )

    front_header = render_page_header("front")
    back_header = render_page_header("back")
    front_template = (
        '<main class="anki-component-card anki-component-card--front {}">\n'.format(scope_class)
        + local_config_markup
        + front_header
        + ("\n\n" if front_header and front_markup else "")
        + front_markup
        + "\n</main>"
    )
    back_template = (
        '<main class="anki-component-card anki-component-card--back {}">\n'.format(scope_class)
        + local_config_markup
        + back_header
        + ("\n\n" if back_header and back_markup else "")
        + back_markup
        + "\n</main>"
    )
    local_config_enabled = "local_config" in config
    front_has_lists = any(
        COMPONENT_REGISTRY[component["type"]].repeatable
        or (
            component["type"] == "regex_input"
            and component.get("questions_field") is not None
        )
        for component in front_components
    )
    back_has_lists = any(
        COMPONENT_REGISTRY[component["type"]].repeatable
        or (
            component["type"] in ("regex_input", "answer_reveal")
            and component.get("questions_field") is not None
        )
        for component in back_components
    )
    front_has_hints = any(
        component["type"] == "hint" for component in front_components
    )
    back_has_hints = any(
        component["type"] == "hint" for component in back_components
    )
    front_has_regex_inputs = any(
        component["type"] == "regex_input" for component in front_components
    )
    back_has_regex_inputs = any(
        component["type"] in ("regex_input", "answer_reveal")
        for component in back_components
    )
    include_activity_runtime = any(
        component["type"] in ("categorize", "categorize_reveal")
        for component in front_components + back_components
    )
    include_sequence_runtime = any(
        component["type"] in ("sequence", "sequence_reveal")
        for component in front_components + back_components
    )
    include_collection_css = any(
        component["type"] == "collection"
        for component in front_components + back_components
    )
    include_interaction_runtime = bool(
        front_has_lists or back_has_lists or interaction is not None
        or user_javascript or include_activity_runtime or include_sequence_runtime
    )
    front_output = _inline_javascript(
        front_template,
        user_javascript,
        include_field_list_renderer=front_has_lists or local_config_enabled,
        include_interaction_runtime=include_interaction_runtime,
        interaction_config=interaction,
        include_hint_runtime=front_has_hints,
        include_regex_input_runtime=front_has_regex_inputs,
        include_activity_runtime=include_activity_runtime,
        include_sequence_runtime=include_sequence_runtime,
    )
    back_output = _inline_javascript(
        back_template,
        user_javascript,
        include_field_list_renderer=back_has_lists or local_config_enabled,
        include_interaction_runtime=include_interaction_runtime,
        interaction_config=interaction,
        include_hint_runtime=back_has_hints,
        include_regex_input_runtime=back_has_regex_inputs,
        include_activity_runtime=include_activity_runtime,
        include_sequence_runtime=include_sequence_runtime,
    )
    front_output = annotate_generated_template(
        front_output,
        config["name"],
        "front",
        config,
        config_path=config_path,
        include_source=True,
    )
    back_output = annotate_generated_template(
        back_output,
        config["name"],
        "back",
        config,
        config_path=config_path,
    )

    javascript = None
    if (
        include_interaction_runtime or user_javascript or front_has_hints or back_has_hints
        or front_has_regex_inputs or back_has_regex_inputs or local_config_enabled
        or include_activity_runtime or include_sequence_runtime
    ):
        javascript = _component_javascript_source(
            user_javascript,
            front_has_lists or back_has_lists or local_config_enabled,
            include_interaction_runtime,
            interaction,
            front_has_hints or back_has_hints,
            front_has_regex_inputs or back_has_regex_inputs,
            include_activity_runtime,
            include_sequence_runtime,
        )

    stylesheet = (
        "/* ATG template CSS scope: {} */\n".format(scope_class)
        + load_editorial_css(scope_class)
    )
    if front_has_hints or back_has_hints:
        stylesheet += load_hint_css(scope_class)
    if front_has_regex_inputs or back_has_regex_inputs:
        stylesheet += load_regex_input_css(scope_class)
    if include_activity_runtime:
        stylesheet += load_activity_css(scope_class)
    if include_sequence_runtime:
        stylesheet += load_sequence_css(scope_class)
    if include_collection_css:
        stylesheet += load_collection_css(scope_class)

    lines = [
        "Anki Template: {}".format(config["name"]),
        "",
        "Create these Anki fields in this order (inferred from components):",
        "",
    ]
    lines.extend("- {}".format(name) for name in field_names)
    lines.extend(
        [
            "",
            "Install front.html as Front Template, back.html as Back Template, "
            "and styling.css as Styling.",
            "This CSS is scoped to this generated Component Mode card template.",
            "Styling is shared by all Card Types in one Anki note type. When adding another "
            "generated template as a Card Type under the same note type, append its "
            "styling.css to the existing shared Styling field; do not replace earlier CSS.",
            "Different Anki note types have separate Styling fields.",
            "Generated JavaScript is embedded automatically; do not install javascript.js separately.",
        ]
    )
    return write_template_files(
        output_root,
        config["name"],
        front_output,
        back_output,
        stylesheet,
        javascript,
        "\n".join(lines) + "\n",
    )
