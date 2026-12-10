import json
import tempfile
import unittest
from pathlib import Path

import generator

ROOT = Path(__file__).parent


class GeneratorTests(unittest.TestCase):
    def setUp(self):
        self.config = {
            "schema_version": 1,
            "note_type": "basic_reversed",
            "fields": [
                {"name": "Term", "type": "text", "required": True, "side": "front", "lang": "de"},
                {"name": "Definition", "type": "text", "required": True, "side": "back", "lang": "ru"},
                {"name": "Image", "type": "image", "side": "back"},
                {"name": "Audio", "type": "audio", "side": "front"},
            ],
        }
        self.card = {"Term": "aufgeben", "Definition": "сдаться", "Image": "aufgeben.jpg", "Audio": "aufgeben.mp3"}

    def test_builds_basic_and_reverse_templates(self):
        templates = generator.build_templates(self.config)
        self.assertIn("{{Term}}", templates["front.html"])
        self.assertIn("{{Definition}}", templates["back.html"])
        self.assertIn("<img", templates["back.html"])
        self.assertIn("[sound:{{Audio}}]", templates["front.html"])
        self.assertIn("{{Definition}}", templates["reverse_front.html"])
        self.assertIn("{{Term}}", templates["reverse_back.html"])

    def test_template_css_is_responsive_and_has_dark_mode(self):
        templates = generator.build_templates(self.config)
        css = templates["style.css"]
        self.assertIn("clamp(18px", css)
        self.assertIn("@media (max-width: 480px)", css)
        self.assertIn(".nightMode.card", css)

    def test_role_does_not_change_template_output(self):
        config_with_role = dict(
            self.config,
            fields=[dict(self.config["fields"][0], role="term")]
            + self.config["fields"][1:],
        )
        self.assertEqual(
            generator.build_templates(self.config),
            generator.build_templates(config_with_role),
        )

    def test_valid_card(self):
        self.assertTrue(generator.validate_card_data(self.config, self.card))

    def test_rejects_missing_required_field(self):
        with self.assertRaisesRegex(ValueError, "Missing required field 'Term'"):
            generator.validate_card_data(self.config, {"Definition": "сдаться"})

    def test_rejects_unknown_fields(self):
        with self.assertRaisesRegex(ValueError, "Unknown field"):
            generator.validate_card_data(self.config, dict(self.card, Defintion="сдаться"))

    def test_rejects_legacy_config(self):
        with self.assertRaisesRegex(ValueError, "schema_version"):
            generator.validate_config({"fields": {"term": {}}})

    def test_rejects_unknown_field_type_and_duplicate_names(self):
        bad = dict(self.config, fields=[dict(self.config["fields"][0], type="html")])
        with self.assertRaisesRegex(ValueError, "Unsupported type"):
            generator.validate_config(bad)
        duplicate = dict(self.config, fields=self.config["fields"] + [dict(self.config["fields"][0])])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            generator.validate_config(duplicate)

    def test_rejects_unsafe_media_path(self):
        card = dict(self.card, Image="../secret.jpg")
        with self.assertRaisesRegex(ValueError, "must be a filename"):
            generator.validate_card_data(self.config, card)

    def test_media_directory_checks_files(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "cover.jpg").touch()
            Path(directory, "cover.mp3").touch()
            card = dict(self.card, Image="cover.jpg", Audio="cover.mp3")
            self.assertTrue(generator.validate_card_data(self.config, card, directory))
            with self.assertRaisesRegex(ValueError, "not found"):
                generator.validate_card_data(self.config, dict(card, Image="missing.jpg"), directory)

    def test_cloze_sides_are_not_duplicated(self):
        config = {
            "schema_version": 1,
            "note_type": "cloze",
            "fields": [
                {"name": "Text", "type": "cloze", "required": True, "side": "both", "lang": "de"},
                {"name": "Hint", "type": "text", "side": "front", "lang": "ru"},
                {"name": "Extra", "type": "text", "side": "both"},
                {"name": "Answer", "type": "text", "side": "back"},
            ],
        }
        templates = generator.build_templates(config)
        front = templates["front.html"]
        back = templates["back.html"]
        self.assertIn("{{cloze:Text}}", front)
        self.assertIn("{{cloze:Text}}", back)
        self.assertIn("{{Hint}}", front)
        self.assertNotIn("{{Hint}}", back)
        self.assertIn("{{Answer}}", back)
        self.assertNotIn("{{Answer}}", front)
        self.assertEqual(front.count("{{Extra}}"), 1)
        self.assertEqual(back.count("{{Extra}}"), 1)

    def test_cloze_parser_accepts_repeated_numbers_and_hint(self):
        text = "{{c1::Haus::дом}} and {{c2::Hund}} and {{c1::Gebäude}}"
        self.assertEqual(generator.parse_cloze_deletions(text), [1, 2, 1])

    def test_cloze_parser_rejects_malformed_markers(self):
        for value in ("{{c1::}}", "{{c1::answer", "{{c0::answer}}", "{{cx::answer}}", "{{c1::answer::}}"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                generator.parse_cloze_deletions(value)

    def test_json_array_and_jsonl_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            array_path = Path(directory, "cards.json")
            array_path.write_text(json.dumps([dict(self.card), dict(self.card, Term="geben")]), encoding="utf-8")
            self.assertEqual(generator.validate_card_input(self.config, array_path), 2)
            jsonl_path = Path(directory, "cards.jsonl")
            jsonl_path.write_text(json.dumps(self.card) + "\n" + json.dumps(dict(self.card, Term="geben")) + "\n", encoding="utf-8")
            self.assertEqual(generator.validate_card_input(self.config, jsonl_path), 2)

    def test_report_lists_valid_and_invalid_records(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "cards.json")
            path.write_text(json.dumps([self.card, dict(self.card, Term="")]), encoding="utf-8")
            from io import StringIO
            output = StringIO()
            valid, errors = generator.validate_card_input(self.config, path, report=True, stream=output)
            self.assertEqual(valid, 1)
            self.assertEqual(len(errors), 1)
            self.assertIn("card 1: OK", output.getvalue())
            self.assertIn("card 2: INVALID", output.getvalue())
            self.assertIn("1/2 card(s) valid", output.getvalue())

    def test_tsv_export(self):
        with tempfile.TemporaryDirectory() as directory:
            cards = Path(directory, "cards.json")
            cards.write_text(json.dumps([self.card]), encoding="utf-8")
            output = Path(directory, "out", "notes.tsv")
            self.assertEqual(generator.export_tsv(self.config, cards, output), 1)
            content = output.read_text(encoding="utf-8")
            self.assertIn("#separator:Tab", content)
            self.assertIn("aufgeben\tсдаться", content)

    def test_apkg_export(self):
        try:
            import genanki
        except ImportError:
            self.skipTest("genanki is not installed")
        with tempfile.TemporaryDirectory() as directory:
            cards = Path(directory, "cards.json")
            cards.write_text(json.dumps([self.card]), encoding="utf-8")
            media = Path(directory, "media")
            media.mkdir()
            (media / "aufgeben.jpg").touch()
            (media / "aufgeben.mp3").touch()
            output = Path(directory, "out", "cards.apkg")
            self.assertEqual(generator.export_apkg(self.config, cards, output, media, "Vocabulary"), 1)
            self.assertTrue(output.is_file())
            self.assertGreater(output.stat().st_size, 0)

    def test_apkg_cloze_export(self):
        try:
            import genanki
        except ImportError:
            self.skipTest("genanki is not installed")
        config = json.loads((ROOT / "examples/cloze.config.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as directory:
            cards = Path(directory, "cards.jsonl")
            cards.write_text(json.dumps({"Text":"Er {{c1::gibt nicht auf}}.", "Hint":"Не сдаваться"}) + "\n", encoding="utf-8")
            output = Path(directory, "cards.apkg")
            self.assertEqual(generator.export_apkg(config, cards, output), 1)
            self.assertTrue(output.is_file())

    def test_generate_and_validate_examples(self):
        config = json.loads((ROOT / "config.example.json").read_text(encoding="utf-8"))
        card = json.loads((ROOT / "examples/card.example.json").read_text(encoding="utf-8"))
        self.assertTrue(generator.validate_card_data(config, card))


if __name__ == "__main__":
    unittest.main()
