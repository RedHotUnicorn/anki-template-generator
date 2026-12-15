"""Embed the original source configuration in generated Front HTML."""

import hashlib
import html
import importlib.metadata
import json
import re
import tomllib
from pathlib import Path

from anki_template_generator.config.common import (
    COMPONENT_SCHEMA_VERSION,
    SCHEMA_VERSION,
)


SOURCE_CONFIG_ELEMENT_ID = "atg-source-config"
_COMMENT_BORDER = "=" * 76


def _safe_comment_text(value):
    """Keep dynamic values safe inside an HTML comment."""
    text = str(value).replace("\r", " ").replace("\n", " ")
    text = text.replace("--", "—")
    text = text.replace("{{", "&#123;&#123;").replace("}}", "&#125;&#125;")
    if text.endswith("-"):
        text = text[:-1] + "—"
    return text


def render_html_comment(title, details=(), indent=""):
    """Render a readable, consistently formatted generated-code comment."""
    lines = [
        indent + "<!--",
        indent + "  " + _COMMENT_BORDER,
        indent + "  ATG " + _safe_comment_text(title),
    ]
    lines.extend(
        indent + "  " + _safe_comment_text(detail)
        for detail in details
    )
    lines.extend(
        [
            indent + "  " + _COMMENT_BORDER,
            indent + "-->",
        ]
    )
    return "\n".join(lines)


def _generator_version():
    try:
        return importlib.metadata.version("anki-template-generator")
    except importlib.metadata.PackageNotFoundError:
        project_file = Path(__file__).resolve().parents[3] / "pyproject.toml"
        try:
            with project_file.open("rb") as handle:
                project = tomllib.load(handle)
            return str(project["project"]["version"])
        except (OSError, KeyError, TypeError, tomllib.TOMLDecodeError):
            return "unknown"


def _read_source_text(config, config_path):
    if config_path is not None:
        source_path = Path(config_path)
        source_bytes = source_path.read_bytes()
        source_text = source_bytes.decode("utf-8")
        source_name = source_path.name
    else:
        source_text = json.dumps(config, ensure_ascii=False, indent=2) + "\n"
        source_bytes = source_text.encode("utf-8")
        source_name = "template.json"
    return source_text, source_name, hashlib.sha256(source_bytes).hexdigest()


def _safe_attribute_text(value):
    """Escape an HTML attribute and neutralize Anki template delimiters."""
    return (
        html.escape(str(value), quote=True)
        .replace("{{", "&#123;&#123;")
        .replace("}}", "&#125;&#125;")
    )


def _source_config_block(config, config_path):
    source_text, source_name, source_sha256 = _read_source_text(
        config, config_path
    )
    schema_default = (
        SCHEMA_VERSION
        if config.get("mode") == "custom_html"
        else COMPONENT_SCHEMA_VERSION
    )
    schema_version = str(config.get("schema_version", schema_default))
    generator_version = _generator_version()

    # Escape HTML so source strings cannot terminate this element or create
    # markup. Also encode Anki's opening "{{" token before its template parser
    # sees the generated Front HTML. HTMLTemplateElement.content.textContent decodes
    # these references back to the exact original UTF-8 JSON text.
    escaped_source = html.escape(source_text, quote=False)
    escaped_source = escaped_source.replace("{{", "&#123;&#123;")

    attributes = [
        'id="{}"'.format(SOURCE_CONFIG_ELEMENT_ID),
        'data-format="application/json"',
        'data-encoding="html-entities"',
        'data-source-file="{}"'.format(_safe_attribute_text(source_name)),
        'data-generator-version="{}"'.format(
            _safe_attribute_text(generator_version)
        ),
        'data-schema-version="{}"'.format(
            _safe_attribute_text(schema_version)
        ),
        'data-source-sha256="{}"'.format(source_sha256),
    ]
    element = (
        "<template\n"
        + "".join("  {}\n".format(attribute) for attribute in attributes)
        + ">"
        + escaped_source
        + "</template>"
    )
    explanation = render_html_comment(
        "SOURCE CONFIGURATION",
        [
            "Original UTF-8 JSON source: {}".format(source_name),
            "Stored in the inert #{} element below.".format(
                SOURCE_CONFIG_ELEMENT_ID
            ),
            "HTML character references protect Anki template delimiters.",
            "Read element.content.textContent to recover the source verbatim.",
            "SHA-256: {}".format(source_sha256),
        ],
    )
    return explanation + "\n" + element


def _metadata_insertion_index(template):
    for pattern in (r"<head\b[^>]*>", r"<html\b[^>]*>", r"<!doctype\b[^>]*>"):
        match = re.search(pattern, template, flags=re.IGNORECASE)
        if match:
            return match.end()
    return 0


def _content_comment_insertion_index(template, metadata_index, metadata_length):
    body = re.search(r"<body\b[^>]*>", template, flags=re.IGNORECASE)
    if body:
        return body.end()

    head_close = re.search(r"</head\s*>", template, flags=re.IGNORECASE)
    if head_close:
        return head_close.end()

    # For a fragment (the usual Anki card-template shape), or an HTML document
    # without an explicit body, place the card-content marker after metadata.
    return metadata_index + metadata_length


def annotate_generated_template(
    template,
    template_name,
    side,
    config,
    config_path=None,
    include_source=False,
):
    """Add source metadata and readable section comments to generated HTML."""
    version_value = _generator_version()
    schema_default = (
        SCHEMA_VERSION
        if config.get("mode") == "custom_html"
        else COMPONENT_SCHEMA_VERSION
    )
    schema_version = config.get("schema_version", schema_default)
    header = render_html_comment(
        "GENERATED {} TEMPLATE".format(side.upper()),
        [
            "Template: {}".format(template_name),
            "Generator: anki-template-generator {}".format(version_value),
            "Configuration schema: {}".format(schema_version),
            "Edit template.json and regenerate; generated HTML is output.",
        ],
    )
    metadata_parts = [header]
    if include_source:
        metadata_parts.append(_source_config_block(config, config_path))
    metadata = "\n\n".join(metadata_parts) + "\n"

    metadata_index = _metadata_insertion_index(template)
    annotated = template[:metadata_index] + "\n" + metadata + template[metadata_index:]

    content_comment = render_html_comment(
        "CARD CONTENT",
        [
            "This section contains the {} card markup.".format(side.lower()),
            (
                "User-authored HTML is preserved as provided."
                if config.get("mode") == "custom_html"
                else "Generated component markup and Anki field placeholders."
            ),
        ],
    )
    comment_index = _content_comment_insertion_index(
        annotated,
        metadata_index + 1,
        len(metadata),
    )
    return (
        annotated[:comment_index]
        + "\n"
        + content_comment
        + "\n"
        + annotated[comment_index:]
    )
