import json
import tempfile
import unittest
from pathlib import Path

import generator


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
            card = dict(self.card, Image="cover.jpg")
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

    def test_cloze_hint_is_valid(self):
        config = {"schema_version": 1, "note_type": "cloze", "fields": [{"name": "Text", "type": "cloze", "required": True}]}
        self.assertTrue(generator.validate_card_data(config, {"Text": "Die {{c1::Antwort::Stadt}} ist groß."}))

    def test_cloze_requires_valid_marker(self):
        config = {"schema_version": 1, "note_type": "cloze", "fields": [{"name": "Text", "type": "cloze"}]}
        for value in ("No deletion", "{{c1::}}", "{{c1::answer"):
            with self.assertRaisesRegex(ValueError, "cloze deletion"):
                generator.validate_card_data(config, {"Text": value})
        with self.assertRaisesRegex(ValueError, "only be used"):
            generator.validate_config(dict(self.config, fields=self.config["fields"] + [{"name": "Gap", "type": "cloze"}]))

    def test_json_array_input(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "cards.json")
            path.write_text(json.dumps([dict(self.card), dict(self.card, Term="geben")]), encoding="utf-8")
            self.assertEqual(generator.validate_card_input(self.config, path), 2)

    def test_jsonl_input(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "cards.jsonl")
            path.write_text(json.dumps(self.card) + "\n" + json.dumps(dict(self.card, Term="geben")) + "\n", encoding="utf-8")
            self.assertEqual(generator.validate_card_input(self.config, path), 2)

    def test_batch_error_includes_card_and_field(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "cards.json")
            path.write_text(json.dumps([dict(self.card), dict(self.card, Term="")]), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "card 2.*Missing required field 'Term'"):
                generator.validate_card_input(self.config, path)

    def test_generate_and_validate_examples(self):
        root = Path(__file__).parent
        config = json.loads((root / "config.example.json").read_text(encoding="utf-8"))
        card = json.loads((root / "examples/card.example.json").read_text(encoding="utf-8"))
        self.assertTrue(generator.validate_card_data(config, card))


if __name__ == "__main__":
    unittest.main()
