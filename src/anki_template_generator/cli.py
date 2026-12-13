"""Command-line dispatch for generating Anki template bundles."""

import argparse
import json
from pathlib import Path

from anki_template_generator.component_mode.generator import generate_component_template
from anki_template_generator.custom_html.generator import generate_custom_html


def generate_config(config_path, output_root):
    config_path = Path(config_path).resolve()
    with config_path.open("r", encoding="utf-8") as handle:
        config = json.load(handle)
    if isinstance(config, dict) and config.get("mode") == "custom_html":
        return generate_custom_html(config, config_path, output_root), "templates"
    if isinstance(config, dict) and (
        config.get("mode") == "component"
        or ("front" in config and "back" in config and "fields" not in config)
    ):
        return generate_component_template(config, output_root, config_path), "component template"
    raise ValueError("Config must use Component Mode or mode: 'custom_html'")


def generate_all_configs(source_root, output_root):
    source_root = Path(source_root).resolve()
    output_root = Path(output_root).resolve()
    if not source_root.is_dir():
        raise ValueError("Input directory does not exist: {}".format(source_root))
    configs = sorted(
        path for path in source_root.rglob("*.json")
        if path.is_file() and output_root not in path.resolve().parents
    )
    if not configs:
        raise ValueError("No JSON files found under {}".format(source_root))
    succeeded = []
    failed = []
    for config_path in configs:
        destination = output_root / config_path.parent.relative_to(source_root)
        try:
            output_dir, _ = generate_config(config_path, destination)
            succeeded.append((config_path, output_dir))
            print("Generated {} -> {}".format(config_path, output_dir))
        except (OSError, ValueError, json.JSONDecodeError) as error:
            failed.append((config_path, error))
            print("Error {}: {}".format(config_path, error))
    print("Batch generation: {} succeeded, {} failed.".format(len(succeeded), len(failed)))
    return succeeded, failed


def main():
    parser = argparse.ArgumentParser(description="Generate Anki card templates")
    subparsers = parser.add_subparsers(dest="command", required=True)
    generate_parser = subparsers.add_parser("generate", help="generate Anki templates")
    generate_parser.add_argument("config", type=Path)
    generate_parser.add_argument("--output", type=Path, default=Path("generated"))
    all_parser = subparsers.add_parser(
        "generate-all", help="recursively generate templates from JSON files"
    )
    all_parser.add_argument("source", type=Path, help="directory containing template JSON files")
    all_parser.add_argument("--output", type=Path, default=Path(".generated"))
    args = parser.parse_args()
    if args.command == "generate-all":
        try:
            _, failed = generate_all_configs(args.source, args.output)
        except (OSError, ValueError) as error:
            parser.exit(1, "Error: {}\\n".format(error))
        if failed:
            parser.exit(1, "Batch generation completed with errors.\\n")
        return
    try:
        output_dir, output_label = generate_config(args.config, args.output)
        print("Generated {} in".format(output_label), output_dir)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        parser.exit(1, "Error: {}\\n".format(error))
