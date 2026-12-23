"""Generation orchestration for Component Mode v4."""

import hashlib
import html
import json
from pathlib import Path

from anki_template_generator.component_mode.answer_v4 import (
    render_answer_task,
    render_task_result_node as render_answer_result,
)
from anki_template_generator.component_mode.cloze_v4 import (
    render_anki_cloze_node,
    render_randomized_cloze_node,
)
from anki_template_generator.component_mode.content_v4 import render_content_node
from anki_template_generator.component_mode.relation_v4 import (
    render_relation_task,
    render_task_result_node as render_relation_result,
)
from anki_template_generator.component_mode.reorder_v4 import (
    render_reorder_task,
    render_task_result_node as render_reorder_result,
)
from anki_template_generator.component_mode.reveal_v4 import render_reveal_task
from anki_template_generator.config.component_v4 import validate_component_v4_semantics
from anki_template_generator.custom_html.resources import _read_custom_template_resource
from anki_template_generator.packaging import write_template_files
from anki_template_generator.rendering.source_config import (
    annotate_generated_template,
    render_html_comment,
)
from anki_template_generator.runtime.bundle_v4 import (
    build_component_v4_javascript,
    component_v4_features,
    inline_component_v4_javascript,
)
from anki_template_generator.themes import load_theme_stylesheet


def _component_v4_card_scope_class(config):
    canonical = json.dumps(
        config, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
    return "atg-scope-" + digest


def _render_header(config, side):
    header = config.get("header")
    if not isinstance(header, dict) or not header.get("enabled", True):
        return ""
    if side not in header.get("show_on", ["front", "back"]):
        return ""
    items = header.get("items", [])
    if not items:
        return ""

    rendered = []
    for item in items:
        position = item.get("position", "left")
        classes = [
            "anki-component-header__item",
            "anki-component-header__item--" + position,
        ]
        style = item.get("style")
        if style:
            classes.append("anki-component-header__item--" + style)
        class_attribute = html.escape(" ".join(classes), quote=True)
        if item["kind"] == "text":
            content = html.escape(item["text"])
            rendered.append('<span class="{}">{}</span>'.format(class_attribute, content))
        else:
            field_name = item["field"]
            rendered.append(
                "{{#" + field_name + '}}<span class="' + class_attribute + '">{{'
                + field_name + "}}</span>{{/" + field_name + "}}"
            )
    return (
        '<header class="anki-component-header" aria-label="Card metadata">'
        + "".join(rendered)
        + "</header>"
    )


def _render_node(node, side, index, config, front_tasks):
    kind = node["kind"]
    details = ["Side: {}".format(side), "Position: {}".format(index)]
    if node.get("id"):
        details.append("ID: {}".format(node["id"]))

    if kind == "content":
        details.append("Role: {}".format(node.get("role", "content")))
        comment = render_html_comment("CONTENT", details)
        if node.get("render", "anki_html") == "anki_cloze":
            markup = render_randomized_cloze_node(
                node, config.get("field_content", {}), side
            )
        else:
            markup = render_content_node(node, config.get("field_content", {}))
    elif kind == "anki_cloze":
        comment = render_html_comment("ANKI CLOZE", details)
        markup = render_anki_cloze_node(node, config.get("field_content", {}))
    elif kind == "task":
        task_type = node.get("task")
        comment = render_html_comment("TASK: {}".format(str(task_type).upper()), details)
        renderers = {
            "relation": render_relation_task,
            "reorder": render_reorder_task,
            "answer": render_answer_task,
            "reveal": render_reveal_task,
        }
        renderer = renderers.get(task_type)
        if renderer is None:
            raise ValueError("Unsupported Component Mode v4 task {!r}.".format(task_type))
        markup = renderer(node, config.get("field_content", {}))
    elif kind == "task_result":
        task_id = node["for"]
        task = next(
            (
                candidate for candidate in front_tasks
                if candidate.get("kind") == "task" and candidate.get("id") == task_id
            ),
            None,
        )
        if task is None:
            raise ValueError("Task result references unknown Front task {!r}.".format(task_id))
        task_type = task.get("task")
        details.append("Task: {}".format(task_type))
        comment = render_html_comment("TASK RESULT: {}".format(str(task_type).upper()), details)
        result_renderers = {
            "relation": render_relation_result,
            "reorder": render_reorder_result,
            "answer": render_answer_result,
        }
        renderer = result_renderers.get(task_type)
        if renderer is None:
            raise ValueError("Task result cannot reference {!r}.".format(task_type))
        markup = renderer(node, front_tasks, config.get("field_content", {}))
    else:
        raise ValueError("Unsupported Component Mode v4 node kind {!r}.".format(kind))
    return comment + "\n" + markup


def _render_side(config, side, scope_class):
    nodes = config[side]
    front_tasks = [
        node for node in config["front"]
        if isinstance(node, dict) and node.get("kind") == "task"
    ]
    header = _render_header(config, side)
    markup = [
        _render_node(node, side, index, config, front_tasks)
        for index, node in enumerate(nodes, start=1)
    ]
    pieces = []
    local_config = config.get("local_config")
    if isinstance(local_config, dict):
        pieces.append(
            '<textarea data-atg-local-config hidden>{{text:'
            + local_config["field"]
            + "}}</textarea>"
        )
    if header:
        pieces.append(header)
    pieces.extend(markup)
    return (
        '<main class="anki-component-card anki-component-card--{} {}">\n'.format(
            side, scope_class
        )
        + "\n\n".join(pieces)
        + "\n</main>"
    )


def _install_text(config, field_names, theme_id, features, javascript):
    lines = [
        "Anki Template: {}".format(config["name"]),
        "Component Mode: v4",
        "Theme: {}".format(theme_id),
        "",
        "Create these Anki fields in this order (inferred from v4 references):",
        "",
    ]
    lines.extend("- {}".format(name) for name in field_names)
    lines.extend(
        [
            "",
            "Install front.html as Front Template, back.html as Back Template, "
            "and styling.css as Styling.",
            "The stylesheet is scoped to this generated card template.",
            "Styling is shared by all Card Types in one Anki note type. Append this "
            "styling.css to the existing shared Styling field when adding another Card Type.",
            "The selected theme is a generation-time choice and is not stored in template.json.",
            "The generated JavaScript runtime is embedded in Front/Back automatically; "
            "javascript.js is provided for inspection only.",
        ]
    )
    if "anki_cloze" in features or "randomized_cloze" in features:
        lines.extend(
            [
                "",
                "This template uses Anki's native Cloze filter and requires a Cloze note type.",
            ]
        )
    if javascript:
        lines.extend(
            [
                "",
                "The configured user JavaScript is included after the built-in v4 runtimes.",
            ]
        )
    return "\n".join(lines) + "\n"


def generate_component_v4_template(
    config,
    output_root,
    config_path=None,
    theme_id="editorial",
):
    """Validate, render, bundle, and package a Component Mode v4 template."""
    validate_component_v4_semantics(config)
    field_content = config.get("field_content", {})
    if not isinstance(field_content, dict):
        raise ValueError("field_content must be an object")

    user_javascript = None
    if config.get("javascript") is not None:
        if config_path is None:
            raise ValueError("'config_path' is required when Component Mode v4 uses 'javascript'")
        user_javascript = _read_custom_template_resource(
            Path(config_path), Path(config["javascript"])
        )

    features = component_v4_features(config)
    field_names = list(field_content.keys())
    local_config = config.get("local_config")
    if isinstance(local_config, dict):
        field_names.append(local_config["field"])

    scope_class = _component_v4_card_scope_class(config)
    front = _render_side(config, "front", scope_class)
    back = _render_side(config, "back", scope_class)
    javascript = build_component_v4_javascript(config, user_javascript)
    front = inline_component_v4_javascript(front, javascript)
    back = inline_component_v4_javascript(back, javascript)
    front = annotate_generated_template(
        front, config["name"], "front", config,
        config_path=config_path, include_source=True,
    )
    back = annotate_generated_template(
        back, config["name"], "back", config, config_path=config_path
    )

    stylesheet = (
        "/* ATG Component Mode v4 theme: {} */\n".format(theme_id)
        + load_theme_stylesheet(theme_id, features=features, scope_class=scope_class)
    )
    install_text = _install_text(
        config, field_names, theme_id, features, user_javascript
    )
    return write_template_files(
        output_root,
        config["name"],
        front,
        back,
        stylesheet,
        javascript,
        install_text,
    )
