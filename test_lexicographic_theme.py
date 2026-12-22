"""Regression tests for the packaged Editorial Lexicographic Entry styling."""

import re
import tempfile
import unittest
from importlib.resources import files
from pathlib import Path

from anki_template_generator.cli import generate_config
from anki_template_generator.runtime.resources import LEXICOGRAPHIC_CSS_ASSETS


ROOT = Path(__file__).parent
CONCEPT_A_CONFIG = ROOT / "docs" / "design" / "archive" / "design_lab" / "editorial_card" / "template.json"


class LexicographicThemeTests(unittest.TestCase):

    def test_lexicographic_module_order_is_explicit(self):
        self.assertEqual(
            tuple(asset_path[-1] for asset_path in LEXICOGRAPHIC_CSS_ASSETS),
            (
                "lexicographic-shell.css",
                "lexicographic-sections.css",
                "lexicographic-controls.css",
                "lexicographic-content.css",
                "lexicographic-responsive.css",
            ),
        )

    def test_each_lexicographic_selector_has_one_scope_placeholder(self):
        css = "".join(
            files("anki_template_generator")
            .joinpath(*asset_path)
            .read_text(encoding="utf-8")
            for asset_path in LEXICOGRAPHIC_CSS_ASSETS
        )
        css = re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)
        for prelude in re.findall(r"([^{}]+)\{", css):
            prelude = prelude.strip()
            if prelude.startswith("@"):
                continue
            for selector in prelude.split(","):
                self.assertEqual(
                    selector.count("__ATG_CARD_SCOPE__"),
                    1,
                    selector.strip(),
                )

    def test_lexicographic_styles_are_packaged_and_scoped(self):
        with tempfile.TemporaryDirectory() as directory:
            output_dir, _ = generate_config(CONCEPT_A_CONFIG, Path(directory))
            front_html = (output_dir / "front.html").read_text(encoding="utf-8")
            stylesheet = (output_dir / "styling.css").read_text(encoding="utf-8")

        normalized_stylesheet = re.sub(r"\s+", " ", stylesheet)

        match = re.search(
            r'<main class="anki-component-card anki-component-card--front (atg-scope-[0-9a-f]{16})">',
            front_html,
        )
        self.assertIsNotNone(match, "generated card should expose its CSS scope")
        scope = ".anki-component-card." + match.group(1)

        self.assertIn(scope + ".anki-component-card--front", stylesheet)
        self.assertIn(
            scope + '.anki-component-card--front .anki-component--term[data-atg-font-size="medium"] h1',
            normalized_stylesheet,
        )
        self.assertIn(
            scope + ".anki-component-card--back .anki-component--definition-list .anki-field-list__item--definition",
            normalized_stylesheet,
        )
        self.assertIn(
            scope + ".anki-component-card--back .anki-component--definition-list",
            stylesheet,
        )
        self.assertIn(
            scope + ".anki-component-card--back .anki-component--example-list .anki-component__heading",
            stylesheet,
        )
        self.assertIn("font-family: Georgia, \"Times New Roman\", serif;", stylesheet)
        self.assertIn(
            scope + ".anki-component-card--back .anki-component--rich-content .anki-component__title",
            stylesheet,
        )
        self.assertNotIn("__ATG_CARD_SCOPE__", stylesheet)

        # Collection shares generic heading markup; lexical heading rules must
        # stay on vocabulary content components instead of changing Collection.
        self.assertNotIn(
            scope + ".anki-component-card--back .anki-component__heading {",
            stylesheet,
        )
        self.assertNotIn(
            scope + ".anki-component-card--back .anki-component--collection .anki-component__heading",
            stylesheet,
        )


if __name__ == "__main__":
    unittest.main()
