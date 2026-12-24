"""End-to-end packaging tests for the standalone Component Mode v4 generator."""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from anki_template_generator.cli import (
    generate_all_configs,
    generate_config,
    generate_loaded_config,
    load_config,
)
from anki_template_generator.component_mode.generator_v4 import generate_component_v4_template
from anki_template_generator.runtime.bundle_v4 import build_component_v4_javascript


V4_EXAMPLES = ROOT / "examples" / "v4"
V3_EXAMPLE = ROOT / "examples" / "v3" / "01-basic-text" / "template.json"


class ComponentV4GenerationTests(unittest.TestCase):
    def test_cli_generates_a_v4_template_from_the_canonical_config(self):
        config_path = V4_EXAMPLES / "01-vocabulary" / "template.json"
        with tempfile.TemporaryDirectory() as directory:
            output_dir, label = generate_config(config_path, Path(directory))
            front = (output_dir / "front.html").read_text(encoding="utf-8")
            back = (output_dir / "back.html").read_text(encoding="utf-8")
            css = (output_dir / "styling.css").read_text(encoding="utf-8")
            install = (output_dir / "INSTALL.txt").read_text(encoding="utf-8")

        self.assertEqual(label, "component template")
        self.assertIn("data-atg-v4-content", front)
        self.assertIn("data-atg-v4-content", back)
        self.assertIn('data-schema-version="4"', front)
        self.assertIn("Term", install)
        self.assertIn("Definitions", install)
        self.assertIn(".anki-component-card.atg-scope-", css)
        self.assertIn(".atg-v4-content--focus", css)
        self.assertIn(".atg-v4-content__table", css)
        self.assertIn("Theme: editorial", install)

    def test_cli_applies_relation_styles_to_select_and_many_to_many(self):
        with tempfile.TemporaryDirectory() as directory:
            for slug in ("02-relation-select", "03-relation-many-to-many"):
                output_dir = generate_config(
                    V4_EXAMPLES / slug / "template.json",
                    Path(directory) / slug,
                )[0]
                front = (output_dir / "front.html").read_text(encoding="utf-8")
                back = (output_dir / "back.html").read_text(encoding="utf-8")
                css = (output_dir / "styling.css").read_text(encoding="utf-8")

                self.assertIn("data-atg-v4-relation", front)
                self.assertIn("data-atg-v4-relation-result", back)
                self.assertIn(".atg-v4-relation__option", css)
                self.assertIn(".atg-v4-relation__result", css)
                self.assertIn(".anki-component-card.atg-scope-", css)

    def test_cli_applies_reorder_styles_to_front_and_back(self):
        with tempfile.TemporaryDirectory() as directory:
            output_dir = generate_config(
                V4_EXAMPLES / "04-reorder" / "template.json",
                Path(directory),
            )[0]
            front = (output_dir / "front.html").read_text(encoding="utf-8")
            back = (output_dir / "back.html").read_text(encoding="utf-8")
            css = (output_dir / "styling.css").read_text(encoding="utf-8")

        self.assertIn("data-atg-v4-reorder", front)
        self.assertIn("data-atg-v4-reorder-result", back)
        self.assertIn(".atg-v4-reorder__row", css)
        self.assertIn(".atg-v4-reorder__expected", css)
        self.assertIn(".anki-component-card.atg-scope-", css)

    def test_cli_applies_cloze_styles_to_native_and_randomized_cloze(self):
        with tempfile.TemporaryDirectory() as directory:
            native_dir = generate_config(
                V4_EXAMPLES / "07-native-cloze" / "template.json",
                Path(directory) / "native",
            )[0]
            randomized_dir = generate_config(
                V4_EXAMPLES / "08-randomized-cloze" / "template.json",
                Path(directory) / "randomized",
            )[0]
            native_front = (native_dir / "front.html").read_text(encoding="utf-8")
            native_css = (native_dir / "styling.css").read_text(encoding="utf-8")
            randomized_front = (randomized_dir / "front.html").read_text(encoding="utf-8")
            randomized_back = (randomized_dir / "back.html").read_text(encoding="utf-8")
            randomized_css = (randomized_dir / "styling.css").read_text(encoding="utf-8")

        self.assertIn("{{cloze:Text}}", native_front)
        self.assertIn(".anki-component-card--front .cloze", native_css)
        self.assertIn(".anki-component-card--back .cloze", native_css)
        self.assertIn("data-atg-v4-random-cloze", randomized_front)
        self.assertIn("data-atg-v4-random-cloze", randomized_back)
        self.assertIn(".atg-v4-random-cloze__output", randomized_css)
        self.assertIn(".anki-component-card.atg-scope-", randomized_css)

    def test_generate_all_processes_templates_but_skips_note_field_sidecars(self):
        with tempfile.TemporaryDirectory() as directory:
            succeeded, failed = generate_all_configs(
                V4_EXAMPLES, Path(directory), combine_css=False
            )
        self.assertEqual(failed, [])
        self.assertEqual(len(succeeded), 8)
        self.assertTrue(all(path.name == "template.json" for path, _ in succeeded))

    def test_all_canonical_families_emit_the_expected_host_markup(self):
        expected = {
            "02-relation-select": ("data-atg-v4-relation", "data-atg-v4-relation-config"),
            "03-relation-many-to-many": ("data-atg-v4-relation", "data-atg-v4-relation-config"),
            "04-reorder": ("data-atg-v4-reorder", "data-atg-v4-reorder-config"),
            "05-answer-regex": ("data-atg-v4-answer", "data-atg-v4-answer-config"),
            "06-reveal": ("data-atg-v4-reveal", "data-atg-v4-reveal-config"),
            "07-native-cloze": ("{{cloze:", None),
            "08-randomized-cloze": ("data-atg-v4-random-cloze", "data-atg-v4-random-cloze-config"),
        }
        with tempfile.TemporaryDirectory() as directory:
            for slug, markers in expected.items():
                output_dir = generate_config(
                    V4_EXAMPLES / slug / "template.json",
                    Path(directory) / slug,
                )[0]
                output = (
                    (output_dir / "front.html").read_text(encoding="utf-8")
                    + (output_dir / "back.html").read_text(encoding="utf-8")
                )
                self.assertIn(markers[0], output, slug)
                if markers[1]:
                    self.assertIn(markers[1], output, slug)

    def test_local_config_is_carried_and_applied_before_v4_parsers(self):
        config_path = V4_EXAMPLES / "01-vocabulary" / "template.json"
        config = load_config(config_path)
        config["local_config"] = {"field": "CardConfig"}
        with tempfile.TemporaryDirectory() as directory:
            output_dir, _ = generate_loaded_config(
                config, config_path, Path(directory)
            )
            front = (output_dir / "front.html").read_text(encoding="utf-8")
            back = (output_dir / "back.html").read_text(encoding="utf-8")
            javascript = (output_dir / "javascript.js").read_text(encoding="utf-8")
            install = (output_dir / "INSTALL.txt").read_text(encoding="utf-8")

        self.assertIn("data-atg-local-config", front)
        self.assertIn("data-atg-local-config", back)
        self.assertIn("CardConfig", install)
        self.assertIn("card_config_v4.js", javascript)
        self.assertIn("AnkiTemplateV4CardConfig.apply(document)", javascript)

    def test_v4_schema_dispatch_wins_over_a_conflicting_mode_value(self):
        config_path = V4_EXAMPLES / "01-vocabulary" / "template.json"
        config = load_config(config_path)
        config["mode"] = "custom_html"
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "mode"):
                generate_loaded_config(config, config_path, Path(directory))

    def test_native_cloze_does_not_add_a_javascript_runtime(self):
        config_path = V4_EXAMPLES / "07-native-cloze" / "template.json"
        config = load_config(config_path)
        with tempfile.TemporaryDirectory() as directory:
            output_dir = generate_component_v4_template(config, directory, config_path)
            self.assertFalse((output_dir / "javascript.js").exists())

    def test_v3_generation_remains_on_the_existing_path(self):
        with tempfile.TemporaryDirectory() as directory:
            _, label = generate_config(V3_EXAMPLE, Path(directory))
            front_path = next(Path(directory).rglob("front.html"))
            front = front_path.read_text(encoding="utf-8")
        self.assertEqual(label, "component template")
        self.assertIn("anki-component--term", front)
        self.assertNotIn('<section class="atg-v4-content', front)

    def test_cli_rejects_an_unknown_theme_before_writing_a_bundle(self):
        config = load_config(V4_EXAMPLES / "01-vocabulary" / "template.json")
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                generate_component_v4_template(config, directory, theme_id="missing")


if __name__ == "__main__":
    unittest.main()
