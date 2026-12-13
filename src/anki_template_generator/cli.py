"""Command-line dispatch for generating Anki template bundles."""

import argparse
import json
from pathlib import Path

from anki_template_generator.component_mode.generator import generate_component_template
from anki_template_generator.custom_html.generator import generate_custom_html


def main():
    parser = argparse.ArgumentParser(description="Generate Anki card templates")
    subparsers = parser.add_subparsers(dest="command", required=True)
    generate_parser = subparsers.add_parser("generate", help="generate Anki templates")
    generate_parser.add_argument("config", type=Path)
    generate_parser.add_argument("--output", type=Path, default=Path("generated"))
    args = parser.parse_args()

    try:
        with args.config.open("r", encoding="utf-8") as handle:
            config = json.load(handle)
        if isinstance(config, dict) and config.get("mode") == "custom_html":
            output_dir = generate_custom_html(config, args.config.resolve(), args.output)
            print("Generated templates in", output_dir)
            return
        if isinstance(config, dict) and (
            config.get("mode") == "component"
            or ("front" in config and "back" in config and "fields" not in config)
        ):
            output_dir = generate_component_template(config, args.output, args.config.resolve())
            print("Generated component template in", output_dir)
            return
        raise ValueError("Config must use Component Mode or mode: 'custom_html'")
    except (OSError, ValueError) as error:
        parser.exit(1, "Error: {}\\n".format(error))
