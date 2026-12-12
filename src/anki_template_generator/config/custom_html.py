"""Validation and normalization of Custom HTML configuration resources."""

from pathlib import Path

from anki_template_generator.config.common import SCHEMA_VERSION, must_mapping, must_string
from anki_template_generator.custom_html.resources import _read_custom_template_resource


def validate_custom_html_config(config, config_path):
    must_mapping(config, "config")
    if config.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("'schema_version' must be {}".format(SCHEMA_VERSION))
    if config.get("mode") != "custom_html":
        raise ValueError("'mode' must be 'custom_html'")
    must_string(config.get("name"), "name")
    if config["name"] in (".", "..") or any(
        separator in config["name"] for separator in ("/", "\\")
    ):
        raise ValueError("'name' must be a single directory name")

    fields = config.get("fields")
    if not isinstance(fields, list) or not fields:
        raise ValueError("'fields' must be a non-empty array")
    field_names = []
    for index, field in enumerate(fields):
        label = "fields[{}]".format(index)
        must_mapping(field, label)
        name = field.get("name")
        must_string(name, label + ".name")
        if any(char in name for char in "{}<>") or any(
            ord(char) < 32 for char in name
        ):
            raise ValueError("'{}.name' contains unsupported characters".format(label))
        if name in field_names:
            raise ValueError("Duplicate field name {!r}".format(name))
        field_names.append(name)
        content_hint = field.get("content_hint", "text")
        if content_hint not in ("text", "audio_markup", "image_markup", "html"):
            raise ValueError(
                "'{}.content_hint' must be text, audio_markup, image_markup, or html".format(
                    label
                )
            )

    resources = {}
    for key in ("front_template", "back_template", "styling", "javascript"):
        if key == "javascript" and (key not in config or config[key] is None):
            continue
        resource_name = config.get(key)
        must_string(resource_name, key)
        resource_path = Path(resource_name)
        if resource_path.is_absolute():
            raise ValueError("'{}' must be relative to template.json".format(key))
        resources[key] = _read_custom_template_resource(
            config_path, resource_path
        )
    return field_names, resources
