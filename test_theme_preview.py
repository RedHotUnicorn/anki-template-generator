import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from scripts.theme_preview import (
    _load_bundle,
    _load_manifest,
    render_anki_template,
)

from anki_template_generator.cli import generate_all_configs


ROOT = Path(__file__).resolve().parent


class ThemePreviewTests(unittest.TestCase):

    def test_default_manifest_renders_a_real_generated_card_bundle(self):
        cases = _load_manifest(ROOT / "preview" / "theme-preview.json")
        case = cases[0]
        bundle = _load_bundle(case["config_path"])
        front = render_anki_template(bundle["front"], case["fields"])
        back = render_anki_template(
            bundle["back"], case["fields"], front_side=front
        )

        self.assertIn(case["fields"]["Term"], front)
        self.assertIn("Meaning", back)
        self.assertIn(
            "Erst kurz vor dem Termin wurde mir bewusst",
            back,
        )
        self.assertIn("font-family: Georgia", bundle["css"])
        self.assertIn('class="anki-component-card anki-component-card--front', front)
        self.assertIn('class="anki-component-card anki-component-card--back', back)

    def test_manifest_can_render_v4_case_with_aubade_theme(self):
        cases = _load_manifest(ROOT / "preview" / "theme-preview.json")
        case = next(item for item in cases if item["theme"] == "aubade")
        bundle = _load_bundle(case["config_path"], case["theme"])
        front = render_anki_template(bundle["front"], case["fields"])
        back = render_anki_template(bundle["back"], case["fields"], front_side=front)

        self.assertIn("die Entscheidung", front)
        self.assertIn("atg-v4-content", bundle["css"])
        self.assertIn("var(--atg-color-canvas)", bundle["css"])
        self.assertIn("Die Entscheidung fiel ihm nicht leicht.", back)

    def test_generate_all_examples_succeeds_without_preview_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                succeeded, failed = generate_all_configs(
                    ROOT / "examples" / "v3",
                    Path(directory),
                    combine_css=False,
                )

        self.assertEqual(failed, [])
        generated_configs = [config_path for config_path, _ in succeeded]
        expected_examples = {
            ROOT / "examples" / "v3" / slug / "template.json"
            for slug in (
                "01-basic-text",
                "02-cloze-native",
                "03-text-rich",
                "04-answer-regex",
                "05-collection",
                "06-categorize",
                "07-reorder",
            )
        }
        self.assertEqual(set(generated_configs), expected_examples)

    def test_renders_raw_html_and_text_filter(self):
        template = "<div>{{Term}}</div><p>{{text:Meaning}}</p>"
        rendered = render_anki_template(
            template,
            {
                "Term": "<em>Entscheidung</em>",
                "Meaning": "<strong>choice</strong> & selection",
            },
        )
        self.assertEqual(
            rendered,
            "<div><em>Entscheidung</em></div><p>choice &amp; selection</p>",
        )

    def test_renders_nested_positive_and_inverted_field_guards(self):
        template = (
            "{{#Present}}<b>{{Present}}</b>"
            "{{#Nested}}<i>{{Nested}}</i>{{/Nested}}"
            "{{/Present}}"
            "{{#Missing}}<i>hidden</i>{{/Missing}}"
            "{{^Missing}}<span>fallback</span>{{/Missing}}"
            "{{^Present}}<span>not shown</span>{{/Present}}"
        )
        rendered = render_anki_template(
            template,
            {"Present": "ready", "Nested": "inside", "Missing": ""},
        )
        self.assertEqual(
            rendered,
            "<b>ready</b><i>inside</i><span>fallback</span>",
        )

    def test_renders_frontside_and_special_card_fields(self):
        rendered = render_anki_template(
            "<section>{{FrontSide}}</section>"
            "<small>{{Card}} / {{Type}} / {{Deck}}</small>",
            {},
            front_side="<h1>Front</h1>",
        )
        self.assertEqual(
            rendered,
            "<section><h1>Front</h1></section>"
            "<small>Preview / Basic / </small>",
        )

    def test_empty_fields_suppress_generated_component_markup(self):
        template = (
            "{{#Term}}<h1>{{Term}}</h1>{{/Term}}"
            "{{#Definitions}}<section>{{Definitions}}</section>{{/Definitions}}"
        )
        rendered = render_anki_template(
            template, {"Term": "Hund", "Definitions": ""}
        )
        self.assertEqual(rendered, "<h1>Hund</h1>")

    def test_rejects_mismatched_closing_conditional(self):
        with self.assertRaises(ValueError):
            render_anki_template(
                "{{#Term}}<b>{{Term}}</i>{{/Other}}",
                {"Term": "Hund", "Other": ""},
            )


if __name__ == "__main__":
    unittest.main()
