#!/usr/bin/env python3
"""Check or deliberately regenerate the generated-output SHA-256 baseline.

Run from any working directory:
    python3 scripts/update_baseline.py          # check current manifest
    python3 scripts/update_baseline.py --write  # approve current output hashes
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASELINE_DIR = ROOT / "tests" / "fixtures" / "baseline"
MANIFEST_PATH = BASELINE_DIR / "sha256.json"


def baseline_scenarios() -> dict[str, Path]:
    custom_html_dir = BASELINE_DIR / "custom_html"
    return {
        "component_example": ROOT / "tests" / "fixtures" / "component_mode" / "template.json",
        "component_term_only": BASELINE_DIR / "component_term_only.json",
        "custom_html_repeatable": custom_html_dir / "template.json",
        "custom_html_repeatable_no_source_js": custom_html_dir / "template_plain.json",
    }


def generate_hashes(config_path: Path, output_root: Path) -> dict[str, str]:
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "generator.py"),
            "generate",
            str(config_path),
            "--output",
            str(output_root),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            "Generation failed for {}:\n{}".format(
                config_path.relative_to(ROOT), result.stderr.strip()
            )
        )

    config = json.loads(config_path.read_text(encoding="utf-8"))
    output_dir = output_root / config["name"]
    if not output_dir.is_dir():
        raise RuntimeError("Generator did not create expected directory: {}".format(output_dir))

    files = sorted(path for path in output_dir.iterdir() if path.is_file())
    if not files:
        raise RuntimeError("Generator created no output files for {}".format(config_path))

    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in files
    }


def collect_manifest() -> dict[str, dict[str, str]]:
    """Generate each scenario twice and reject non-deterministic output."""
    manifest: dict[str, dict[str, str]] = {}
    with tempfile.TemporaryDirectory(prefix="atg-baseline-") as temporary_directory:
        temporary_root = Path(temporary_directory)
        for scenario, config_path in baseline_scenarios().items():
            first = generate_hashes(config_path, temporary_root / scenario / "first")
            second = generate_hashes(config_path, temporary_root / scenario / "second")
            if first != second:
                raise RuntimeError(
                    "Non-deterministic output for {}. Refusing to update the baseline.".format(
                        scenario
                    )
                )
            manifest[scenario] = first
    return manifest


def describe_differences(
    expected: dict[str, dict[str, str]],
    actual: dict[str, dict[str, str]],
) -> list[str]:
    differences: list[str] = []
    for scenario in sorted(set(expected) | set(actual)):
        expected_files = expected.get(scenario, {})
        actual_files = actual.get(scenario, {})
        for filename in sorted(set(expected_files) | set(actual_files)):
            old = expected_files.get(filename)
            new = actual_files.get(filename)
            if old != new:
                if old is None:
                    differences.append("{} / {}: new output {}".format(scenario, filename, new))
                elif new is None:
                    differences.append("{} / {}: output file removed (was {})".format(
                        scenario, filename, old
                    ))
                else:
                    differences.append("{} / {}: {} -> {}".format(
                        scenario, filename, old, new
                    ))
    return differences


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check or deliberately regenerate the output SHA-256 baseline."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--write",
        action="store_true",
        help="write the newly generated hashes after confirming deterministic output",
    )
    mode.add_argument(
        "--check",
        action="store_true",
        help="compare generated output with the committed manifest (default)",
    )
    args = parser.parse_args()

    try:
        actual = collect_manifest()
        expected = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        differences = describe_differences(expected, actual)

        if args.write:
            MANIFEST_PATH.write_text(
                json.dumps(actual, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
            print("Updated {}.".format(MANIFEST_PATH.relative_to(ROOT)))
            if differences:
                print("{} output hash(es) changed.".format(len(differences)))
                for difference in differences:
                    print("  " + difference)
            else:
                print("The baseline was already up to date.")
            return 0

        if differences:
            print("Output baseline is out of date:", file=sys.stderr)
            for difference in differences:
                print("  " + difference, file=sys.stderr)
            print(
                "\nAfter reviewing the generated output, run "
                "'python3 scripts/update_baseline.py --write' to approve it.",
                file=sys.stderr,
            )
            print("\nGenerated manifest:", file=sys.stderr)
            print(json.dumps(actual, indent=2, sort_keys=True), file=sys.stderr)
            return 1

        print("Output baseline is up to date and deterministic.")
        return 0
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print("Error: {}".format(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
