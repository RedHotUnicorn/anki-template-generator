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
            config = dict(self.config, fields=[dict(field) for field in self.config["fields"]])
            card = dict(self.card, Image="cover.jpg")
            self.assertTrue(generator.validate_card_data(config, card, directory))
            with self.assertRaisesRegex(ValueError, "not found"):
                generator.validate_card_data(config, dict(card, Image="missing.jpg"), directory)

    def test_cloze_config_and_template(self):
        config = {
            "schema_version": 1,
            "note_type": "cloze",
            "fields": [
                {"name": "Text", "type": "cloze", "required": True, "lang": "de"},
                {"name": "Hint", "type": "text", "side": "front"},
                {"name": "Image", "type": "image", "side": "back"},
            ],
        }
        templates = generator.build_templates(config)
        self.assertIn("{{cloze:Text}}", templates["front.html"])
        self.assertIn("{{cloze:Text}}", templates["back.html"])
        self.assertTrue(generator.validate_card_data(config, {"Text": "{{c1::Haus}}", "Hint": "дом"}))

    def test_cloze_requires_marker_and_rejects_wrong_note_type(self):
        config = {"schema_version": 1, "note_type": "cloze", "fields": [{"name": "Text", "type": "cloze"}]}
        with self.assertRaisesRegex(ValueError, "cloze deletion"):
            generator.validate_card_data(config, {"Text": "No deletion"})
        with self.assertRaisesRegex(ValueError, "only be used"):
            generator.validate_config(dict(self.config, fields=self.config["fields"] + [{"name": "Gap", "type": "cloze"}]))

    def test_generate_and_validate_examples(self):
        root = Path(__file__).parent
        config = json.loads((root / "config.example.json").read_text(encoding="utf-8"))
        card = json.loads((root / "examples/card.example.json").read_text(encoding="utf-8"))
        self.assertTrue(generator.validate_card_data(config, card))


if __name__ == "__main__":
    unittest.main()
