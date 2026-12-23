"""Command-line dispatch for generating Anki template bundles."""

import argparse
import json
import sys
from pathlib import Path

from anki_template_generator.component_mode.generator import generate_component_template
from anki_template_generator.component_mode.generator_v4 import generate_component_v4_template
from anki_template_generator.custom_html.generator import generate_custom_html
from anki_template_generator.packaging import (
    remove_combined_stylesheet,
    write_combined_stylesheet,
)
from anki_template_generator.themes import available_themes


def load_config(config_path):
    config_path = Path(config_path).resolve()
    with config_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def generate_loaded_config(config, config_path, output_root, theme_id="editorial"):
    if isinstance(config, dict) and config.get("mode") == "custom_html":
        return generate_custom_html(config, config_path, output_root), "templates"
    if isinstance(config, dict) and config.get("schema_version") == 4:
        return generate_component_v4_template(
            config, output_root, config_path, theme_id=theme_id
        ), "component template"
    if isinstance(config, dict) and (
        config.get("mode") == "component"
        or ("front" in config and "back" in config and "fields" not in config)
    ):
        return generate_component_template(config, output_root, config_path), "component template"
    raise ValueError("Config must use Component Mode or mode: 'custom_html'")


def generate_config(config_path, output_root, theme_id="editorial"):
    config_path = Path(config_path).resolve()
    config = load_config(config_path)
    return generate_loaded_config(config, config_path, output_root, theme_id=theme_id)


def _safe_template_name(name):
    return (
        isinstance(name, str)
        and bool(name.strip())
        and name not in (".", "..")
        and not any(separator in name for separator in ("/", "\\"))
        and not any(ord(character) < 32 for character in name)
    )


def generate_all_configs(source_root, output_root, combine_css=True, theme_id="editorial"):
    source_root = Path(source_root).resolve()
    output_root = Path(output_root).resolve()
    if not source_root.is_dir():
        raise ValueError("Input directory does not exist: {}".format(source_root))
    if output_root == source_root:
        raise ValueError("Output directory must be different from the input directory")

    output_is_inside_source = source_root in output_root.parents
    configs = sorted(
        path for path in source_root.rglob("*.json")
        if path.is_file()
        and path.name != "note-fields.json"
        and not (
            output_is_inside_source
            and output_root in path.resolve().parents
        )
    )
    if not configs:
        raise ValueError("No JSON files found under {}".format(source_root))

    prepared = {}
    errors = {}
    output_targets = {}
    for config_path in configs:
        try:
            config = load_config(config_path)
        except (OSError, ValueError) as error:
            errors[config_path] = error
            continue

        destination = output_root / config_path.parent.relative_to(source_root)
        name = config.get("name") if isinstance(config, dict) else None
        target_key = None
        if _safe_template_name(name):
            target_dir = (destination / name).resolve()
            target_key = str(target_dir).casefold()
            output_targets.setdefault(target_key, []).append(config_path)
        prepared[config_path] = (config, destination, target_key)

    for target_key, target_configs in output_targets.items():
        if len(target_configs) < 2:
            continue
        target_dir = prepared[target_configs[0]][1] / prepared[target_configs[0]][0]["name"]
        message = "Output collision: multiple config files would write to {}".format(target_dir)
        for config_path in target_configs:
            errors[config_path] = ValueError(message)

    succeeded = []
    failed = []
    for config_path in configs:
        if config_path in errors:
            error = errors[config_path]
            failed.append((config_path, error))
            print("Error {}: {}".format(config_path, error), file=sys.stderr)
            continue

        config, destination, _ = prepared[config_path]
        try:
            output_dir, _ = generate_loaded_config(
                config, config_path, destination, theme_id=theme_id
            )
            succeeded.append((config_path, output_dir))
            print("Generated {} -> {}".format(config_path, output_dir))
        except (OSError, ValueError) as error:
            failed.append((config_path, error))
            print("Error {}: {}".format(config_path, error), file=sys.stderr)

    output_directories = [output_dir for _, output_dir in succeeded]
    if combine_css:
        combined_path = write_combined_stylesheet(output_directories, output_root)
        if combined_path is not None:
            print("Combined CSS -> {}".format(combined_path))
    else:
        remove_combined_stylesheet(output_directories, output_root)

    print("Batch generation: {} succeeded, {} failed.".format(len(succeeded), len(failed)))
    return succeeded, failed


def main():
    parser = argparse.ArgumentParser(description="Generate Anki card templates")
    subparsers = parser.add_subparsers(dest="command", required=True)
    generate_parser = subparsers.add_parser("generate", help="generate Anki templates")
    generate_parser.add_argument("config", type=Path)
    generate_parser.add_argument("--output", type=Path, default=Path("generated"))
    generate_parser.add_argument(
        "--theme", choices=available_themes(), default="editorial",
        help="Component Mode v4 visual theme (default: editorial)",
    )
    all_parser = subparsers.add_parser(
        "generate-all", help="recursively generate templates from JSON files"
    )
    all_parser.add_argument("source", type=Path, help="directory containing template JSON files")
    all_parser.add_argument("--output", type=Path, default=Path(".generated"))
    all_parser.add_argument(
        "--theme", choices=available_themes(), default="editorial",
        help="Component Mode v4 visual theme (default: editorial)",
    )
    all_parser.add_argument(
        "--no-combined-css",
        action="store_false",
        dest="combine_css",
        default=True,
        help="skip the default combined.css stylesheet at the output root",
    )
    args = parser.parse_args()
    if args.command == "generate-all":
        try:
            _, failed = generate_all_configs(
                args.source, args.output, combine_css=args.combine_css,
                theme_id=args.theme,
            )
        except (OSError, ValueError) as error:
            parser.exit(1, "Error: {}\n".format(error))
        if failed:
            parser.exit(1, "Batch generation completed with errors.\n")
        return
    try:
        output_dir, output_label = generate_config(
            args.config, args.output, theme_id=args.theme
        )
        print("Generated {} in".format(output_label), output_dir)
    except (OSError, ValueError) as error:
        parser.exit(1, "Error: {}\n".format(error))
