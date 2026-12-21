"""Regression tests for the packaged Editorial Lexicographic Entry styling."""

import re
import tempfile
import unittest
from pathlib import Path

from anki_template_generator.cli import generate_config


ROOT = Path(__file__).parent
CONCEPT_A_CONFIG = ROOT / "examples" / "design_lab" / "editorial_card" / "template.json"


class LexicographicThemeTests(unittest.TestCase):
    def test_lexicographic_styles_are_packaged_and_scoped(self):
        with tempfile.TemporaryDirectory() as directory:
            output_dir, _ = generate_config(CONCEPT_A_CONFIG, Path(directory))
            front_html = (output_dir / "front.html").read_text(encoding="utf-8")
            stylesheet = (output_dir / "styling.css").read_text(encoding="utf-8")

        match = re.search(
            r'<main class="anki-component-card anki-component-card--front (atg-scope-[0-9a-f]{16})">',
            front_html,
        )
        self.assertIsNotNone(match, "generated card should expose its CSS scope")
        scope = ".anki-component-card." + match.group(1)

        self.assertIn(scope + ".anki-component-card--front", stylesheet)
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
        self.assertNotIn("33263f78ff52b268", stylesheet)

        # Collection shares generic heading markup; lexical heading rules must
        # stay on the three lexical repeatables instead of changing Collection.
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
