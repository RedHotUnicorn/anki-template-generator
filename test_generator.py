import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import generator

ROOT = Path(__file__).parent
SCRIPT = ROOT / "generator.py"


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

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], text=True, capture_output=True)

    def test_builds_basic_and_reverse_templates_without_duplicate_both_fields(self):
        config = dict(self.config, fields=self.config["fields"] + [{"name": "Shared", "type": "text", "side": "both"}])
        templates = generator.build_templates(config)
        self.assertIn("{{Term}}", templates["front.html"])
        self.assertIn("{{Definition}}", templates["reverse_front.html"])
        self.assertEqual(templates["back.html"].count("{{Shared}}"), 0)
        self.assertEqual(templates["front.html"].count("{{Shared}}"), 1)
        self.assertEqual(templates["reverse_front.html"].count("{{Shared}}"), 1)
        self.assertEqual(templates["reverse_back.html"].count("{{Shared}}"), 0)
        self.assertIn("{{Definition}}", templates["back.html"])
        self.assertIn("<img", templates["back.html"])
        self.assertIn("[sound:{{Audio}}]", templates["front.html"])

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
            Path(directory, "sound.mp3").touch()
            card = dict(self.card, Image="cover.jpg", Audio="sound.mp3")
            self.assertTrue(generator.validate_card_data(self.config, card, directory))
            with self.assertRaisesRegex(ValueError, "not found"):
                generator.validate_card_data(self.config, dict(card, Image="missing.jpg"), directory)

    def cloze_config(self):
        return {
            "schema_version": 1,
            "note_type": "cloze",
            "fields": [
                {"name": "Text", "type": "cloze", "required": True, "side": "front", "lang": "de"},
                {"name": "Hint", "type": "text", "side": "front", "lang": "ru"},
                {"name": "Shared", "type": "text", "side": "both"},
                {"name": "Answer", "type": "text", "side": "back"},
            ],
        }

    def test_cloze_sides_are_correct_and_not_duplicated(self):
        templates = generator.build_templates(self.cloze_config())
        front, back = templates["front.html"], templates["back.html"]
        self.assertEqual(front.count("{{cloze:Text}}"), 1)
        self.assertEqual(back.count("{{cloze:Text}}"), 1)
        self.assertIn("{{Hint}}", front)
        self.assertNotIn("{{Hint}}", back)
        self.assertEqual(front.count("{{Shared}}"), 1)
        self.assertEqual(back.count("{{Shared}}"), 1)
        self.assertIn("{{Answer}}", back)
        self.assertNotIn("{{Answer}}", front)

    def test_cloze_parser_accepts_multiple_and_repeated_numbers_with_hints(self):
        text = "{{c1::Haus::дом}} und {{c2::Hund}}; {{c1::Gebäude}}"
        self.assertEqual(generator.parse_cloze_deletions(text), [1, 2, 1])

    def test_cloze_parser_rejects_malformed_markers(self):
        for value in ("{{c1::}}", "{{c1::answer", "{{c0::answer}}", "{{cx::answer}}", "{{c1::a {{c2::b}}", "{{c1::answer::}}"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                generator.parse_cloze_deletions(value)
        with self.assertRaisesRegex(ValueError, "valid Anki cloze"):
            generator.validate_card_data(self.cloze_config(), {"Text": "No cloze"})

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
            cards.write_text(json.dumps([self.card, dict(self.card, Term="geben")]), encoding="utf-8")
            output = Path(directory, "out", "notes.tsv")
            self.assertEqual(generator.export_tsv(self.config, cards, output), 2)
            content = output.read_text(encoding="utf-8")
            self.assertIn("#separator:Tab\n#html:false\n#columns:Term\tDefinition\tImage\tAudio", content)
            self.assertIn("aufgeben\tсдаться\taufgeben.jpg\taufgeben.mp3", content)

    def test_cli_generate_validate_report_and_export(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory, "config.json")
            config_path.write_text(json.dumps(self.config), encoding="utf-8")
            cards_path = Path(directory, "cards.json")
            cards_path.write_text(json.dumps([self.card, dict(self.card, Term="geben")]), encoding="utf-8")
            generated = Path(directory, "generated")
            result = self.run_cli("generate", config_path, "--output", generated)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((generated / "front.html").is_file())
            result = self.run_cli("validate", config_path, cards_path, "--report")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("card 1: OK", result.stdout)
            tsv_path = Path(directory, "notes.tsv")
            result = self.run_cli("export-tsv", config_path, cards_path, tsv_path)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(tsv_path.is_file())

    def test_cli_report_exits_nonzero_for_invalid_cards(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory, "config.json")
            config_path.write_text(json.dumps(self.config), encoding="utf-8")
            cards_path = Path(directory, "cards.json")
            cards_path.write_text(json.dumps([self.card, dict(self.card, Term="")]), encoding="utf-8")
            result = self.run_cli("validate", config_path, cards_path, "--report")
            self.assertEqual(result.returncode, 1)
            self.assertIn("card 1: OK", result.stdout)
            self.assertIn("card 2: INVALID", result.stdout)

    def test_examples_are_valid(self):
        config = json.loads((ROOT / "config.example.json").read_text(encoding="utf-8"))
        card = json.loads((ROOT / "examples/card.example.json").read_text(encoding="utf-8"))
        self.assertTrue(generator.validate_card_data(config, card))


if __name__ == "__main__":
    unittest.main()
