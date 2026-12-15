"""Orchestration for user-authored Custom HTML templates."""

import re
import sys

from anki_template_generator.config.custom_html import validate_custom_html_config
from anki_template_generator.custom_html.validation import validate_custom_html
from anki_template_generator.packaging import write_template_files
from anki_template_generator.rendering.scripts import _inline_javascript
from anki_template_generator.rendering.source_config import (
    annotate_generated_template,
)


def generate_custom_html(config, config_path, output_root):
    field_names, resources = validate_custom_html_config(config, config_path)
    front_template = resources["front_template"]
    back_template = resources["back_template"]
    front_has_lists = bool(
        re.search(r"\bdata-anki-list(?:\s|=|>)", front_template, re.IGNORECASE)
    )
    back_has_lists = bool(
        re.search(r"\bdata-anki-list(?:\s|=|>)", back_template, re.IGNORECASE)
    )
    back_uses_frontside = bool(
        re.search(r"\{\{\s*FrontSide\s*\}\}", back_template)
    )
    warnings = []
    for key, filename in (
        ("front_template", "front.html"),
        ("back_template", "back.html"),
    ):
        warnings.extend(
            validate_custom_html(config, filename, resources[key], field_names)
        )
    for warning in warnings:
        print("Warning: {}".format(warning), file=sys.stderr)

    javascript = resources.get("javascript")
    front = _inline_javascript(
        front_template, javascript, include_field_list_renderer=front_has_lists
    )
    back = _inline_javascript(
        back_template,
        javascript,
        include_field_list_renderer=back_has_lists
        or (back_uses_frontside and front_has_lists),
    )
    front = annotate_generated_template(
        front,
        config["name"],
        "front",
        config,
        config_path=config_path,
        include_source=True,
    )
    back = annotate_generated_template(
        back,
        config["name"],
        "back",
        config,
        config_path=config_path,
    )
    lines = [
        "Anki Template: {}".format(config["name"]),
        "",
        "1. Create a note type in Anki and add these fields in this order:",
    ]
    lines.extend("- {}".format(name) for name in field_names)
    lines.extend(
        [
            "",
            "2. Open the note type's card template editor.",
            "3. Copy front.html into Front Template.",
            "4. Copy back.html into Back Template.",
            "5. Copy styling.css into Styling.",
            "6. Add your note content separately in Anki; this generator creates templates only.",
        ]
    )
    if "javascript" in resources and resources["javascript"].strip():
        lines.extend(
            [
                "",
                "JavaScript is already embedded in front.html and back.html. "
                "javascript.js is retained as the editable source.",
                "For repeat-safe event binding, use "
                "window.AnkiTemplate.bindOnce(element, eventName, key, handler, options).",
            ]
        )
    return write_template_files(
        output_root,
        config["name"],
        front,
        back,
        resources["styling"],
        resources.get("javascript") if "javascript" in resources else None,
        "\n".join(lines) + "\n",
    )
