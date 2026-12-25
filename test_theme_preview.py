import base64
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from scripts.theme_preview import (
    _field_value,
    _load_bundle,
    _load_manifest,
    _slug,
    _validate_layout_assertions,
    _visual_baseline_path,
    render_anki_template,
)

from anki_template_generator.cli import generate_all_configs


ROOT = Path(__file__).resolve().parent
V4_PREVIEW_FEATURES = {
    "01-vocabulary": ("data-atg-v4-content", "atg-v4-content"),
    "02-relation-select": ("data-atg-v4-relation", "atg-v4-relation"),
    "03-relation-many-to-many": ("data-atg-v4-relation", "atg-v4-relation"),
    "04-reorder": ("data-atg-v4-reorder", "atg-v4-reorder"),
    "05-answer-regex": ("data-atg-v4-answer", "atg-v4-answer"),
    "06-reveal": ("data-atg-v4-reveal", "atg-v4-reveal"),
    "07-native-cloze": ('class="cloze"', ".cloze"),
    "08-randomized-cloze": ("data-atg-v4-random-cloze", "atg-v4-random-cloze"),
}


class ThemePreviewTests(unittest.TestCase):

    def setUp(self):
        self.cases = _load_manifest(ROOT / "preview" / "theme-preview.json")

    def test_preview_supplies_the_anki_card_id_special_field(self):
        self.assertEqual(_field_value("CardID", {}, ""), "Preview")

    def test_default_manifest_renders_a_real_generated_card_bundle(self):
        case = self.cases[0]
        bundle = _load_bundle(case["config_path"])
        front = render_anki_template(bundle["front"], case["fields"])
        back = render_anki_template(
            bundle["back"], case["fields"], front_side=front, side="back"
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

    def test_aubade_manifest_covers_all_canonical_v4_examples_and_sidecars(self):
        aubade_cases = [case for case in self.cases if case["theme"] == "aubade"]
        expected_configs = {
            "examples/v4/{}/template.json".format(slug)
            for slug in V4_PREVIEW_FEATURES
        }
        actual_configs = {
            case["config_path"].relative_to(ROOT).as_posix()
            for case in aubade_cases
        }

        self.assertEqual(actual_configs, expected_configs)
        self.assertEqual(len(aubade_cases), 8)
        for case in aubade_cases:
            expected_sidecar = (
                case["config_path"].parent / "note-fields.json"
            )
            self.assertEqual(case["fields_file"], str(expected_sidecar.relative_to(ROOT)))
            self.assertTrue(case["fields"])
            self.assertEqual(case["sides"], ["front", "back"])
            self.assertEqual(case["modes"], ["light", "night"])
            self.assertEqual(
                {(item["name"], item["width"], item["height"]) for item in case["viewports"]},
                {("desktop", 1280, 900), ("phone", 390, 844)},
            )

    def test_editorial_and_aubade_share_the_same_v4_vocabulary_fixture(self):
        paired_cases = [
            case for case in self.cases
            if case["name"] in {
                "Editorial — Vocabulary / Content",
                "Aubade — Vocabulary / Content",
            }
        ]

        self.assertEqual({case["theme"] for case in paired_cases}, {"editorial", "aubade"})
        self.assertEqual(len(paired_cases), 2)
        self.assertEqual(
            {case["config_path"] for case in paired_cases},
            {ROOT / "examples" / "v4" / "01-vocabulary" / "template.json"},
        )
        self.assertEqual(
            {case["fields_file"] for case in paired_cases},
            {"examples/v4/01-vocabulary/note-fields.json"},
        )
        self.assertEqual(paired_cases[0]["fields"], paired_cases[1]["fields"])
        for case in paired_cases:
            self.assertEqual(case["layout_assertions"]["card_min_width_ratio"], 0.9)
            self.assertEqual(case["layout_assertions"]["content_min_width_ratio"], 0.9)
            self.assertTrue(
                case["layout_assertions"]["content_no_internal_vertical_scroll"]
            )

    def test_relation_preview_cases_pair_both_themes_for_both_task_shapes(self):
        expected = {
            "02-relation-select": {
                "Editorial — Relation / Select",
                "Aubade — Relation / Select",
            },
            "03-relation-many-to-many": {
                "Editorial — Relation / Many-to-many",
                "Aubade — Relation / Many-to-many",
            },
        }
        for slug, names in expected.items():
            paired_cases = [case for case in self.cases if case["name"] in names]
            with self.subTest(example=slug):
                self.assertEqual({case["name"] for case in paired_cases}, names)
                self.assertEqual({case["theme"] for case in paired_cases}, {"editorial", "aubade"})
                self.assertEqual(len(paired_cases), 2)
                self.assertEqual(
                    {case["config_path"] for case in paired_cases},
                    {ROOT / "examples" / "v4" / slug / "template.json"},
                )
                self.assertEqual(
                    {case["fields_file"] for case in paired_cases},
                    {"examples/v4/" + slug + "/note-fields.json"},
                )
                self.assertEqual(paired_cases[0]["fields"], paired_cases[1]["fields"])
                for case in paired_cases:
                    self.assertEqual(case["sides"], ["front", "back"])
                    self.assertEqual(case["modes"], ["light", "night"])
                    self.assertEqual(
                        {(item["name"], item["width"], item["height"]) for item in case["viewports"]},
                        {("desktop", 1280, 900), ("phone", 390, 844)},
                    )
                    bundle = _load_bundle(case["config_path"], case["theme"])
                    front = render_anki_template(
                        bundle["front"], case["fields"], side="front"
                    )
                    back = render_anki_template(
                        bundle["back"],
                        case["fields"],
                        front_side=front,
                        side="back",
                    )
                    self.assertIn("data-atg-v4-relation", front)
                    self.assertIn("data-atg-v4-relation-result", back)
                    self.assertIn("atg-v4-relation", bundle["css"])

    def test_all_v4_families_have_paired_theme_previews(self):
        expected_names = {
            "02-relation-select": ("Editorial — Relation / Select", "Aubade — Relation / Select"),
            "03-relation-many-to-many": ("Editorial — Relation / Many-to-many", "Aubade — Relation / Many-to-many"),
            "04-reorder": ("Editorial — Reorder", "Aubade — Reorder"),
            "05-answer-regex": ("Editorial — Answer / Regex", "Aubade — Answer / Regex"),
            "06-reveal": ("Editorial — Reveal", "Aubade — Reveal"),
            "07-native-cloze": ("Editorial — Native Cloze", "Aubade — Native Cloze"),
            "08-randomized-cloze": ("Editorial — Randomized Cloze", "Aubade — Randomized Cloze"),
        }
        for slug, names in expected_names.items():
            paired = [case for case in self.cases if case["name"] in names]
            with self.subTest(example=slug):
                self.assertEqual({case["name"] for case in paired}, set(names))
                self.assertEqual({case["theme"] for case in paired}, {"editorial", "aubade"})
                self.assertEqual(len(paired), 2)
                self.assertEqual(
                    {case["config_path"] for case in paired},
                    {ROOT / "examples" / "v4" / slug / "template.json"},
                )
                self.assertEqual(
                    {case["fields_file"] for case in paired},
                    {"examples/v4/" + slug + "/note-fields.json"},
                )
                self.assertEqual(paired[0]["fields"], paired[1]["fields"])
                for case in paired:
                    self.assertEqual(case["sides"], ["front", "back"])
                    self.assertEqual(case["modes"], ["light", "night"])
                    self.assertEqual(
                        {(item["name"], item["width"], item["height"]) for item in case["viewports"]},
                        {("desktop", 1280, 900), ("phone", 390, 844)},
                    )
                    bundle = _load_bundle(case["config_path"], case["theme"])
                    front = render_anki_template(
                        bundle["front"], case["fields"], side="front"
                    )
                    back = render_anki_template(
                        bundle["back"],
                        case["fields"],
                        front_side=front,
                        side="back",
                    )
                    self.assertIn("anki-component-card--front", front)
                    self.assertIn("anki-component-card--back", back)
                    self.assertTrue(bundle["css"].strip())
                    if slug == "06-reveal":
                        self.assertIn("data-atg-v4-reveal-previous", front)
                        self.assertIn("data-atg-v4-reveal-next", front)
                    elif slug == "07-native-cloze":
                        self.assertIn('class="cloze"', front)
                        self.assertIn('class="cloze"', back)

    def test_visual_regression_is_enabled_for_both_vocabulary_themes_only(self):
        visual_cases = [case for case in self.cases if case["visual_regression"]]
        self.assertEqual(
            {case["name"] for case in visual_cases},
            {
                "Editorial — Vocabulary / Content",
                "Aubade — Vocabulary / Content",
            },
        )
        self.assertEqual(
            _visual_baseline_path("editorial-vocabulary-content-back-phone-light"),
            ROOT / "tests" / "visual_baselines" / "editorial-vocabulary-content-back-phone-light.json",
        )

    def test_all_visual_regression_variants_have_valid_committed_baselines(self):
        visual_cases = [case for case in self.cases if case["visual_regression"]]
        checked = 0
        for case in visual_cases:
            for side in case["sides"]:
                for viewport in case["viewports"]:
                    for mode in case["modes"]:
                        slug = "{}-{}-{}-{}".format(
                            _slug(case["name"]),
                            side,
                            _slug(viewport["name"]),
                            mode,
                        )
                        path = _visual_baseline_path(slug)
                        with self.subTest(baseline=path.name):
                            self.assertTrue(path.is_file())
                            baseline = json.loads(path.read_text(encoding="utf-8"))
                            self.assertEqual(baseline["format"], "atg-visual-grid-v1")
                            self.assertEqual(
                                (baseline["grid_width"], baseline["grid_height"]),
                                (48, 48),
                            )
                            self.assertEqual(
                                (baseline["source_width"], baseline["source_height"]),
                                (viewport["width"], viewport["height"]),
                            )
                            png = base64.b64decode(baseline["png_base64"])
                            self.assertTrue(png.startswith(bytes([137, 80, 78, 71, 13, 10, 26, 10])))
                        checked += 1
        self.assertEqual(checked, 16)

    def test_vocabulary_labels_are_part_of_the_existing_content_markup(self):
        case = next(
            item for item in self.cases
            if item["name"] == "Editorial — Vocabulary / Content"
        )
        bundle = _load_bundle(case["config_path"], case["theme"])
        back = render_anki_template(
            bundle["back"], case["fields"], side="back"
        )

        self.assertIn("atg-v4-content--prompt", back)
        self.assertLess(
            back.index("die Haustür"),
            back.index('<span class="atg-v4-content__label">Meaning</span>'),
        )

        for label in ("Meaning", "In context", "Memory cue"):
            with self.subTest(label=label):
                self.assertIn(
                    '<span class="atg-v4-content__label">{}</span>'.format(label),
                    back,
                )

    def test_all_aubade_examples_generate_front_back_and_feature_styles(self):
        aubade_cases = {
            case["config_path"].parent.name: case
            for case in self.cases
            if case["theme"] == "aubade"
        }

        self.assertEqual(set(aubade_cases), set(V4_PREVIEW_FEATURES))
        for slug, (markup_marker, css_marker) in V4_PREVIEW_FEATURES.items():
            with self.subTest(example=slug):
                case = aubade_cases[slug]
                bundle = _load_bundle(case["config_path"], case["theme"])
                front = render_anki_template(
                    bundle["front"], case["fields"], side="front"
                )
                back = render_anki_template(
                    bundle["back"],
                    case["fields"],
                    front_side=front,
                    side="back",
                )

                self.assertIn("anki-component-card--front", front)
                self.assertIn("anki-component-card--back", back)
                self.assertIn(markup_marker, front)
                self.assertIn(css_marker, bundle["css"])

        native_case = aubade_cases["07-native-cloze"]
        native_bundle = _load_bundle(native_case["config_path"], "aubade")
        native_front = render_anki_template(
            native_bundle["front"], native_case["fields"], side="front"
        )
        native_back = render_anki_template(
            native_bundle["back"],
            native_case["fields"],
            front_side=native_front,
            side="back",
        )
        self.assertIn('<span class="cloze">[...]</span>', native_front)
        self.assertIn('<span class="cloze">bellt</span>', native_back)

    def test_manifest_can_render_v4_case_with_aubade_theme(self):
        case = next(
            item for item in self.cases
            if item["config_path"].parent.name == "01-vocabulary"
        )
        bundle = _load_bundle(case["config_path"], case["theme"])
        front = render_anki_template(bundle["front"], case["fields"])
        back = render_anki_template(
            bundle["back"], case["fields"], front_side=front, side="back"
        )

        self.assertIn("die Haustür", front)
        self.assertIn("atg-v4-content", bundle["css"])
        self.assertIn("var(--atg-color-canvas)", bundle["css"])
        self.assertIn("Der Schlüssel steckt noch in der Haustür.", back)

    def test_generic_term_case_covers_a_sentence_length_value_at_compact_desktop_width(self):
        case = next(
            item for item in self.cases
            if item["name"] == "Editorial — generic Term with sentence-length field"
        )

        self.assertEqual(
            case["config_path"],
            ROOT / "tests" / "fixtures" / "baseline" / "component_term_only.json",
        )
        self.assertEqual(case["theme"], "editorial")
        self.assertEqual(case["viewports"], [
            {"name": "compact-desktop", "width": 651, "height": 673}
        ])
        self.assertEqual(case["layout_assertions"]["card_min_width_ratio"], 0.9)
        self.assertEqual(case["layout_assertions"]["term_min_width_ratio"], 0.8)
        self.assertTrue(case["layout_assertions"]["term_no_internal_scroll"])
        self.assertIn("Obwohl ich mich seit Wochen", case["fields"]["Term"])

    def test_term_layout_assertion_rejects_a_narrow_text_column(self):
        case = {
            "name": "Generic Term",
            "layout_assertions": {
                "card_min_width_ratio": 0.9,
                "term_min_width_ratio": 0.8,
                "term_no_internal_scroll": True,
            },
        }
        narrow_layout = {
            "card": {"viewportWidthRatio": 0.98},
            "term": {"widthRatio": 0.43, "hasInternalVerticalScroll": False},
        }
        readable_layout = {
            "card": {"viewportWidthRatio": 0.98},
            "term": {"widthRatio": 0.94, "hasInternalVerticalScroll": False},
        }
        viewport = {"name": "compact-desktop"}

        with self.assertRaisesRegex(ValueError, "uses 43.0%"):
            _validate_layout_assertions(
                case, narrow_layout, "front", viewport
            )

        _validate_layout_assertions(
            case, readable_layout, "front", viewport
        )

        narrow_card_layout = {
            "card": {"viewportWidthRatio": 0.48},
            "term": {"widthRatio": 0.94, "hasInternalVerticalScroll": False},
        }
        with self.assertRaisesRegex(ValueError, "Card container uses 48.0%"):
            _validate_layout_assertions(
                case, narrow_card_layout, "front", viewport
            )

        scrollable_layout = {
            "card": {"viewportWidthRatio": 0.98},
            "term": {"widthRatio": 0.94, "hasInternalVerticalScroll": True},
        }
        with self.assertRaisesRegex(ValueError, "internal vertical scrollbar"):
            _validate_layout_assertions(
                case, scrollable_layout, "front", viewport
            )

    def test_content_layout_assertions_reject_narrow_sections_and_nested_scroll(self):
        case = {
            "name": "Vocabulary / Content",
            "layout_assertions": {
                "content_min_width_ratio": 0.9,
                "content_no_internal_vertical_scroll": True,
            },
        }
        narrow_layout = {
            "v4Content": [
                {
                    "role": "focus",
                    "widthRatio": 0.62,
                    "hasInternalVerticalScroll": False,
                }
            ]
        }
        with self.assertRaisesRegex(ValueError, "uses 62.0%"):
            _validate_layout_assertions(
                case, narrow_layout, "front",
                {"name": "desktop"},
            )

        scrollable_layout = {
            "v4Content": [
                {
                    "role": "recall",
                    "widthRatio": 0.98,
                    "hasInternalVerticalScroll": True,
                }
            ]
        }
        with self.assertRaisesRegex(ValueError, "internal vertical scrollbar"):
            _validate_layout_assertions(
                case, scrollable_layout, "back",
                {"name": "phone"},
            )

        readable_layout = {
            "v4Content": [
                {
                    "role": "focus",
                    "widthRatio": 0.98,
                    "hasInternalVerticalScroll": False,
                },
                {
                    "role": "context",
                    "widthRatio": 0.98,
                    "hasInternalVerticalScroll": False,
                },
            ]
        }
        _validate_layout_assertions(
            case, readable_layout, "back",
            {"name": "desktop"},
        )

    def test_term_layout_assertion_rejects_a_missing_term_heading(self):
        case = {
            "name": "Generic Term",
            "layout_assertions": {"term_min_width_ratio": 0.8},
        }
        with self.assertRaisesRegex(ValueError, "Term heading is missing"):
            _validate_layout_assertions(
                case, {"term": None}, "front",
                {"name": "compact-desktop"},
            )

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

    def test_renders_native_cloze_filter_for_the_first_card(self):
        value = "Canberra was founded in {{c1::1913}}; {{c2::Australia}}."
        front = render_anki_template(
            "{{cloze:Text}}", {"Text": value}, side="front"
        )
        back = render_anki_template(
            "{{cloze:Text}}", {"Text": value}, side="back"
        )

        self.assertEqual(
            front,
            'Canberra was founded in <span class="cloze">[...]</span>; Australia.',
        )
        self.assertEqual(
            back,
            'Canberra was founded in <span class="cloze">1913</span>; '
            '<span class="cloze">Australia</span>.',
        )

    def test_renders_native_cloze_hint_on_the_front(self):
        rendered = render_anki_template(
            "{{cloze:Text}}",
            {"Text": "The {{c1::Canberra::capital}} is in Australia."},
            side="front",
        )
        self.assertEqual(
            rendered,
            'The <span class="cloze">[capital]</span> is in Australia.',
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
            template, {"Present": "ready", "Nested": "inside", "Missing": ""},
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
            side="back",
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
