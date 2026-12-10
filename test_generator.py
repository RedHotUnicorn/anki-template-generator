import csv
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import generator

ROOT = Path(__file__).parent


class GeneratorTests(unittest.TestCase):
    def setUp(self):
        self.config = {
            "schema_version": 1,
            "model_key": "test-vocabulary",
            "model_name": "Test Vocabulary",
            "note_type": "basic_reversed",
            "fields": [
                {"name": "Term", "type": "text", "required": True, "side": "front", "lang": "de"},
                {"name": "Definition", "type": "text", "required": True, "side": "back", "lang": "ru"},
                {"name": "Image", "type": "image", "side": "back"},
                {"name": "Audio", "type": "audio", "side": "front"},
            ],
        }
        self.card = {
            "_note_id": "test-note-001",
            "Term": "aufgeben",
            "Definition": "сдаться",
            "Image": "aufgeben.jpg",
            "Audio": "aufgeben.mp3",
        }

    def _build_templates_for_role(self, role, name="Term", side="front"):
        other_side = "back" if side == "front" else "front"
        config = {
            "schema_version": 1,
            "model_key": "template-test",
            "model_name": "Template Test",
            "note_type": "basic",
            "fields": [
                {"name": name, "type": "text", "role": role, "side": side, "lang": "de"},
                {"name": "Other", "type": "text", "side": other_side},
            ],
        }
        return generator.build_templates(config)

    def _json_config(self, note_type="basic", required=False):
        return {
            "schema_version": 1,
            "model_key": "json-content-test",
            "model_name": "JSON Content Test",
            "note_type": note_type,
            "fields": [
                {
                    "name": "Items",
                    "type": "text",
                    "required": required,
                    "side": "front",
                    "content_format": "json",
                },
                {"name": "Answer", "type": "text", "side": "back"},
            ],
        }

    def _custom_html_files(self, directory, javascript=None, front=None, back=None):
        root = Path(directory)
        config = {
            "schema_version": 1,
            "mode": "custom_html",
            "name": "Vocabulary",
            "fields": [
                {"name": "Lemma", "content_hint": "text"},
                {"name": "MeaningEN", "content_hint": "text"},
                {"name": "ExampleDE", "content_hint": "html"},
            ],
            "front_template": "front.html",
            "back_template": "back.html",
            "styling": "styling.css",
        }
        (root / "front.html").write_text(
            front if front is not None else "<main>{{Lemma}}</main>\n",
            encoding="utf-8",
        )
        (root / "back.html").write_text(
            back if back is not None else "<main>{{MeaningEN}}</main>\n",
            encoding="utf-8",
        )
        (root / "styling.css").write_text(".card { color: black; }\n", encoding="utf-8")
        if javascript is not None:
            config["javascript"] = "javascript.js"
            (root / "javascript.js").write_text(javascript, encoding="utf-8")
        config_path = root / "template.json"
        config_path.write_text(json.dumps(config), encoding="utf-8")
        return config_path, config

    def _capture_apkg_ids(self, genanki):
        captured = {
            "deck_ids": [],
            "deck_names": [],
            "model_ids": [],
            "model_names": [],
            "model_fields": [],
            "note_guids": [],
            "note_fields": [],
        }

        class CapturingDeck(genanki.Deck):
            def __init__(self, deck_id, name, description=""):
                captured["deck_ids"].append(deck_id)
                captured["deck_names"].append(name)
                super().__init__(deck_id, name, description)

        class CapturingModel(genanki.Model):
            def __init__(self, model_id, name, *args, **kwargs):
                captured["model_ids"].append(model_id)
                captured["model_names"].append(name)
                captured["model_fields"].append(
                    [field["name"] for field in kwargs["fields"]]
                )
                super().__init__(model_id, name, *args, **kwargs)

        class CapturingNote(genanki.Note):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                captured["note_guids"].append(self.guid)
                captured["note_fields"].append(list(self.fields))

        patcher = patch.multiple(
            genanki,
            Deck=CapturingDeck,
            Model=CapturingModel,
            Note=CapturingNote,
        )
        return patcher, captured

    def test_builds_basic_and_reverse_templates(self):
        templates = generator.build_templates(self.config)
        self.assertIn("{{Term}}", templates["front.html"])
        self.assertIn("{{Definition}}", templates["back.html"])
        self.assertIn("<img", templates["back.html"])
        self.assertIn("[sound:{{Audio}}]", templates["front.html"])
        self.assertIn("{{Definition}}", templates["reverse_front.html"])
        self.assertIn("{{Term}}", templates["reverse_back.html"])
        basic_templates = generator.build_templates(dict(self.config, note_type="basic"))
        self.assertEqual(set(basic_templates), {"front.html", "back.html", "style.css"})

    def test_template_css_is_responsive_and_has_dark_mode(self):
        templates = generator.build_templates(self.config)
        css = templates["style.css"]
        self.assertIn("clamp(18px", css)
        self.assertIn("@media (max-width: 480px)", css)
        self.assertIn(".nightMode.card", css)

    def test_term_role_uses_primary_component(self):
        templates = self._build_templates_for_role("term")
        self.assertIn('class="field field-Term component-primary" lang="de"', templates["front.html"])
        self.assertIn(".field.component-primary", templates["style.css"])

    def test_translation_role_uses_translation_component(self):
        templates = self._build_templates_for_role("translation", name="Translation", side="back")
        self.assertIn('class="field field-Translation component-translation" lang="de"', templates["back.html"])
        self.assertIn(".field.component-translation", templates["style.css"])

    def test_mnemonic_role_uses_callout_component(self):
        templates = self._build_templates_for_role("mnemonic", name="Mnemonic", side="back")
        self.assertIn('class="field field-Mnemonic component-callout" lang="de"', templates["back.html"])
        self.assertIn(".field.component-callout", templates["style.css"])
        self.assertIn(".nightMode.card .component-callout", templates["style.css"])

    def test_field_without_role_keeps_standard_markup(self):
        templates = generator.build_templates(self.config)
        self.assertIn('class="field field-Term" lang="de"', templates["front.html"])
        self.assertNotIn("component-", templates["front.html"])

    def test_unimplemented_role_keeps_standard_template_output(self):
        config_with_role = dict(
            self.config,
            fields=[dict(self.config["fields"][0], role="pronunciation")]
            + self.config["fields"][1:],
        )
        self.assertEqual(
            generator.build_templates(self.config),
            generator.build_templates(config_with_role),
        )

    def test_empty_mnemonic_remains_inside_conditional_guard(self):
        templates = self._build_templates_for_role("mnemonic", name="Mnemonic", side="back")
        self.assertIn(
            '{{#Mnemonic}}<div class="field field-Mnemonic component-callout" lang="de">'
            "{{Mnemonic}}</div>{{/Mnemonic}}",
            templates["back.html"],
        )

    def test_accepts_valid_field_role(self):
        config = dict(
            self.config,
            fields=[dict(self.config["fields"][0], role="mnemonic")]
            + self.config["fields"][1:],
        )
        self.assertTrue(generator.validate_config(config))

    def test_accepts_field_without_role(self):
        self.assertTrue(generator.validate_config(self.config))

    def test_accepts_valid_model_identity(self):
        self.assertTrue(generator.validate_config(self.config))

    def test_rejects_missing_model_key(self):
        config = dict(self.config)
        del config["model_key"]
        with self.assertRaisesRegex(ValueError, "model_key"):
            generator.validate_config(config)

    def test_rejects_invalid_model_keys(self):
        invalid_keys = (
            "",
            " ",
            " leading",
            "trailing ",
            "Uppercase",
            "with space",
            "with_underscore",
            "double--hyphen",
            "-leading-hyphen",
            "trailing-hyphen-",
            "café",
            None,
            1,
            [],
        )
        for model_key in invalid_keys:
            with self.subTest(model_key=model_key), self.assertRaisesRegex(ValueError, "model_key"):
                generator.validate_config(dict(self.config, model_key=model_key))

    def test_rejects_missing_or_invalid_model_name(self):
        config = dict(self.config)
        del config["model_name"]
        with self.assertRaisesRegex(ValueError, "model_name"):
            generator.validate_config(config)
        for model_name in ("", " ", None, 1, []):
            with self.subTest(model_name=model_name), self.assertRaisesRegex(ValueError, "model_name"):
                generator.validate_config(dict(self.config, model_name=model_name))

    def test_accepts_json_content_format_for_text_in_basic_and_reversed(self):
        for note_type in ("basic", "basic_reversed"):
            with self.subTest(note_type=note_type):
                self.assertTrue(generator.validate_config(self._json_config(note_type)))

    def test_rejects_unknown_content_format_values(self):
        for content_format in ("delimited", None, False, [], {}):
            with self.subTest(content_format=content_format):
                config = self._json_config()
                config["fields"][0]["content_format"] = content_format
                with self.assertRaisesRegex(ValueError, "content_format"):
                    generator.validate_config(config)

    def test_rejects_json_content_format_for_non_text_types(self):
        for field_type in ("image", "audio", "cloze"):
            with self.subTest(field_type=field_type):
                config = self._json_config()
                config["fields"][0]["type"] = field_type
                with self.assertRaisesRegex(ValueError, "content_format"):
                    generator.validate_config(config)

    def test_rejects_content_format_for_cloze_note_type(self):
        config = {
            "schema_version": 1,
            "model_key": "cloze-format-test",
            "model_name": "Cloze Format Test",
            "note_type": "cloze",
            "fields": [
                {"name": "Text", "type": "cloze", "content_format": "json"}
            ],
        }
        with self.assertRaisesRegex(ValueError, "content_format"):
            generator.validate_config(config)

    def test_json_content_validates_and_preserves_element_order(self):
        config = self._json_config()
        card = {"_note_id": "json-list-001", "Items": ["first", "second", "third"], "Answer": "answer"}
        self.assertTrue(generator.validate_card_data(config, card))
        rendered = generator.prepare_card_data(config, card)["Items"]
        self.assertLess(rendered.index("first"), rendered.index("second"))
        self.assertLess(rendered.index("second"), rendered.index("third"))

    def test_json_content_accepts_single_item(self):
        config = self._json_config()
        card = {"_note_id": "json-list-002", "Items": ["one"], "Answer": "answer"}
        self.assertTrue(generator.validate_card_data(config, card))
        self.assertIn("<li class=\"content-list-item\">one</li>", generator.prepare_card_data(config, card)["Items"])

    def test_optional_empty_json_array_becomes_empty_string(self):
        config = self._json_config()
        card = {"_note_id": "json-list-003", "Items": [], "Answer": "answer"}
        self.assertTrue(generator.validate_card_data(config, card))
        self.assertEqual(generator.prepare_card_data(config, card)["Items"], "")

    def test_required_empty_json_array_is_rejected(self):
        config = self._json_config(required=True)
        with self.assertRaisesRegex(ValueError, "Missing required field 'Items'"):
            generator.validate_card_data(config, {"_note_id": "json-list-004", "Items": [], "Answer": "answer"})

    def test_json_content_rejects_non_array_values(self):
        invalid_values = (
            "text",
            {},
            1,
            True,
            None,
            [["nested"]],
            [{"title": "Short", "text": "value"}],
        )
        config = self._json_config()
        for value in invalid_values:
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "Items"):
                generator.validate_card_data(
                    config,
                    {"_note_id": "json-list-005", "Items": value, "Answer": "answer"},
                )

    def test_json_content_rejects_empty_items_with_one_based_index(self):
        config = self._json_config()
        for value in (["first", ""], ["first", "  "]):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, r"Items\[2\]"):
                generator.validate_card_data(
                    config,
                    {"_note_id": "json-list-006", "Items": value, "Answer": "answer"},
                )

    def test_json_content_escapes_html_and_preserves_newlines(self):
        rendered = generator.render_content(
            ["<script>alert(1)</script>", "</li><b>text</b>", 'A & B < C > D "quoted"']
        )
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", rendered)
        self.assertIn("&lt;/li&gt;&lt;b&gt;text&lt;/b&gt;", rendered)
        self.assertIn("A &amp; B &lt; C &gt; D &quot;quoted&quot;", rendered)
        self.assertEqual(rendered.count("<li class="), 3)
        self.assertEqual(rendered.count("</li>"), 3)
        self.assertNotIn("<script>", rendered)
        newline_rendered = generator.render_content(["first\nsecond"])
        self.assertIn("first\nsecond", newline_rendered)
        self.assertIn("white-space: pre-wrap", generator.build_templates(self._json_config())["style.css"])

    def test_empty_json_content_renders_to_empty_string(self):
        self.assertEqual(generator.render_content([]), "")

    def test_prepare_card_data_does_not_mutate_input_and_escapes_mixed_text(self):
        config = self._json_config()
        config["fields"].extend(
            [
                {"name": "Image", "type": "image", "side": "back"},
                {"name": "Audio", "type": "audio", "side": "back"},
            ]
        )
        card = {
            "_note_id": "json-list-007",
            "Items": ["<item>"],
            "Answer": "<plain & text>",
            "Image": "cover.jpg",
            "Audio": "voice.mp3",
        }
        original = dict(card, Items=list(card["Items"]))
        prepared = generator.prepare_card_data(config, card)
        self.assertIsNot(prepared, card)
        self.assertEqual(card, original)
        self.assertEqual(prepared["Items"], generator.render_content(card["Items"]))
        self.assertNotIn("_note_id", prepared)
        self.assertEqual(prepared["Answer"], "&lt;plain &amp; text&gt;")
        self.assertEqual(prepared["Image"], "cover.jpg")
        self.assertEqual(prepared["Audio"], "voice.mp3")

    def test_prepare_card_data_renders_each_json_field_once(self):
        config = self._json_config()
        card = {"_note_id": "json-list-008", "Items": ["one"], "Answer": "answer"}
        with patch("generator.render_content", wraps=generator.render_content) as renderer:
            generator.prepare_card_data(config, card)
        renderer.assert_called_once_with(["one"])

    def test_accepts_all_supported_field_roles(self):
        for role in generator.FIELD_ROLES:
            with self.subTest(role=role):
                config = dict(
                    self.config,
                    fields=[dict(self.config["fields"][0], role=role)]
                    + self.config["fields"][1:],
                )
                self.assertTrue(generator.validate_config(config))

    def test_rejects_unknown_field_role(self):
        config = dict(
            self.config,
            fields=[dict(self.config["fields"][0], role="unknown")]
            + self.config["fields"][1:],
        )
        with self.assertRaisesRegex(ValueError, "role"):
            generator.validate_config(config)

    def test_rejects_invalid_field_role_values(self):
        for role in (None, 1, [], {}):
            with self.subTest(role=role), self.assertRaisesRegex(ValueError, "role"):
                config = dict(
                    self.config,
                    fields=[dict(self.config["fields"][0], role=role)]
                    + self.config["fields"][1:],
                )
                generator.validate_config(config)

    def test_legacy_config_without_roles_still_generates_templates(self):
        templates = generator.build_templates(self.config)
        self.assertIn("{{Term}}", templates["front.html"])
        self.assertIn("{{Definition}}", templates["back.html"])

    def test_valid_card(self):
        self.assertTrue(generator.validate_card_data(self.config, self.card))

    def test_note_id_validation_preserves_exact_unicode_value(self):
        for note_id in (
            "entropy-001",
            " Entropy ",
            "сущность-α",
            "é",
            "e\u0301",
            "x" * generator.MAX_NOTE_ID_LENGTH,
        ):
            with self.subTest(note_id=note_id):
                card = dict(self.card, _note_id=note_id)
                self.assertTrue(generator.validate_card_data(self.config, card))
                self.assertEqual(generator.note_identity_payload(self.config, card),
                                 json.dumps(
                                     [self.config["model_key"], note_id],
                                     ensure_ascii=False,
                                     separators=(",", ":"),
                                 ))
        self.assertNotEqual(
            generator.note_identity_payload(
                self.config, dict(self.card, _note_id="é")
            ),
            generator.note_identity_payload(
                self.config, dict(self.card, _note_id="e\u0301")
            ),
        )

    def test_note_id_validation_rejects_missing_invalid_and_oversized_values(self):
        invalid_ids = (
            None,
            1,
            True,
            [],
            {},
            "",
            " \t ",
            "line\nbreak",
            "x" * (generator.MAX_NOTE_ID_LENGTH + 1),
            "\ud800",
        )
        for note_id in invalid_ids:
            with self.subTest(note_id=repr(note_id)), self.assertRaisesRegex(ValueError, "_note_id"):
                generator.validate_card_data(
                    self.config,
                    dict(self.card, _note_id=note_id),
                )
        card_without_id = dict(self.card)
        del card_without_id["_note_id"]
        with self.assertRaisesRegex(ValueError, "_note_id"):
            generator.validate_card_data(self.config, card_without_id)

    def test_duplicate_note_identity_is_rejected_for_the_whole_batch(self):
        duplicate = dict(self.card, _note_id="same-note")
        with tempfile.TemporaryDirectory() as directory:
            cards_path = Path(directory, "cards.json")
            cards_path.write_text(json.dumps([duplicate, dict(duplicate)]), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "card 1, card 2"):
                generator.validate_card_input(self.config, cards_path)
            for export in (generator.export_tsv, generator.export_apkg):
                output_path = Path(directory, "{}.out".format(export.__name__))
                with self.subTest(export=export.__name__), self.assertRaisesRegex(
                    ValueError, "card 1, card 2"
                ):
                    export(self.config, cards_path, output_path)
                self.assertFalse(output_path.exists())

            from io import StringIO

            output = StringIO()
            valid, errors = generator.validate_card_input(
                self.config,
                cards_path,
                report=True,
                stream=output,
            )
            self.assertEqual(valid, 0)
            self.assertEqual(len(errors), 2)
            self.assertEqual(output.getvalue().count("INVALID"), 2)
            self.assertIn("same-note", output.getvalue())
            self.assertIn("card 1, card 2", output.getvalue())

    def test_tsv_and_apkg_use_the_same_guid_for_html_content(self):
        import genanki

        config = self._json_config()
        card = {
            "_note_id": "guid-html-0",
            "Items": ["<item>\twith\nlines"],
            "Answer": "Ответ",
        }
        patcher, ids = self._capture_apkg_ids(genanki)
        with tempfile.TemporaryDirectory() as directory:
            cards_path = Path(directory, "cards.json")
            cards_path.write_text(json.dumps([card], ensure_ascii=False), encoding="utf-8")
            tsv_path = Path(directory, "cards.tsv")
            apkg_path = Path(directory, "cards.apkg")

            generator.export_tsv(config, cards_path, tsv_path)
            with patcher:
                generator.export_apkg(config, cards_path, apkg_path)

            contents = tsv_path.read_text(encoding="utf-8")
            rows = list(csv.reader(io.StringIO(contents), delimiter="\t"))

        guid_column = int(next(
            line.split(":", 1)[1]
            for line in contents.splitlines()
            if line.startswith("#guid column:")
        )) - 1
        self.assertIn("#html:true\n", contents)
        self.assertEqual(guid_column, 0)
        self.assertIn("<", rows[4][guid_column])
        self.assertEqual(rows[4][guid_column], ids["note_guids"][0])
        self.assertEqual(rows[4][1:], [
            generator.prepare_card_data(config, card)["Items"],
            "Ответ",
        ])

    def test_rejects_missing_required_field(self):
        with self.assertRaisesRegex(ValueError, "Missing required field 'Term'"):
            generator.validate_card_data(
                self.config,
                {"_note_id": "missing-term", "Definition": "сдаться"},
            )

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
            "model_key": "cloze-render-test",
            "model_name": "Cloze Render Test",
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
            array_path.write_text(
                json.dumps(
                    [
                        dict(self.card),
                        dict(self.card, _note_id="test-note-002", Term="geben"),
                    ]
                ),
                encoding="utf-8",
            )
            self.assertEqual(generator.validate_card_input(self.config, array_path), 2)
            jsonl_path = Path(directory, "cards.jsonl")
            jsonl_path.write_text(
                json.dumps(self.card)
                + "\n"
                + json.dumps(dict(self.card, _note_id="test-note-003", Term="geben"))
                + "\n",
                encoding="utf-8",
            )
            self.assertEqual(generator.validate_card_input(self.config, jsonl_path), 2)

    def test_report_lists_valid_and_invalid_records(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "cards.json")
            path.write_text(
                json.dumps(
                    [
                        self.card,
                        dict(self.card, _note_id="invalid-note", Term=""),
                    ]
                ),
                encoding="utf-8",
            )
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
            self.assertIn("#html:false", content)
            self.assertIn("#guid column:1\n", content)
            rows = list(csv.reader(io.StringIO(content), delimiter="\t"))
            self.assertEqual(
                rows[3],
                ["#columns:GUID", "Term", "Definition", "Image", "Audio"],
            )
            self.assertEqual(rows[4][1:], ["aufgeben", "сдаться", "aufgeben.jpg", "aufgeben.mp3"])
            self.assertIn("aufgeben\tсдаться", content)

    def test_tsv_json_export_uses_html_and_round_trips_values(self):
        config = self._json_config()
        card = {
            "_note_id": "json-tsv-001",
            "Items": ["first\tline\nsecond line", 'quote " & <tag>'],
            "Answer": "<literal> & text",
        }
        with tempfile.TemporaryDirectory() as directory:
            cards_path = Path(directory, "cards.json")
            cards_path.write_text(json.dumps([card]), encoding="utf-8")
            output_path = Path(directory, "notes.tsv")
            with patch("generator.render_content", wraps=generator.render_content) as renderer:
                self.assertEqual(generator.export_tsv(config, cards_path, output_path), 1)
            renderer.assert_called_once_with(card["Items"])

            contents = output_path.read_text(encoding="utf-8")
            self.assertIn("#html:true", contents)
            self.assertIn("#guid column:1\n", contents)
            rows = list(csv.reader(io.StringIO(contents), delimiter="\t"))
            expected = generator.prepare_card_data(config, card)
            self.assertEqual(rows[3], ["#columns:GUID", "Items", "Answer"])
            import genanki

            expected_guid = genanki.guid_for(
                generator.note_identity_payload(config, card)
            )
            self.assertEqual(rows[4][0], expected_guid)
            self.assertEqual(rows[4][1:], [expected["Items"], expected["Answer"]])
            self.assertNotIn("_note_id", rows[3])

    def test_apkg_json_export_uses_same_prepared_values_as_tsv(self):
        config = self._json_config()
        card = {
            "_note_id": "json-apkg-001",
            "Items": ["one", "<two>"],
            "Answer": "<plain & text>",
        }
        captured_notes = []

        class FakeModel:
            def __init__(self, *args, **kwargs):
                pass

        class FakeDeck:
            def __init__(self, *args, **kwargs):
                pass

            def add_note(self, note):
                pass

        class FakeNote:
            def __init__(self, model, fields, guid):
                captured_notes.append((fields, guid))

        class FakePackage:
            def __init__(self, deck):
                pass

            def write_to_file(self, path):
                Path(path).touch()

        fake_genanki = SimpleNamespace(
            guid_for=lambda value: value,
            Model=FakeModel,
            Deck=FakeDeck,
            Note=FakeNote,
            Package=FakePackage,
        )

        with tempfile.TemporaryDirectory() as directory:
            cards_path = Path(directory, "cards.json")
            cards_path.write_text(json.dumps([card]), encoding="utf-8")
            output_path = Path(directory, "cards.apkg")
            with patch.dict("sys.modules", {"genanki": fake_genanki}):
                self.assertEqual(
                    generator.export_apkg(config, cards_path, output_path),
                    1,
                )

        expected = generator.prepare_card_data(config, card)
        expected_guid_payload = json.dumps(
            [config["model_key"], card["_note_id"]],
            ensure_ascii=False,
            separators=(",", ":"),
        )
        self.assertEqual(
            captured_notes,
            [([expected["Items"], expected["Answer"]], expected_guid_payload)],
        )

    def test_apkg_export(self):
        try:
            import genanki
        except ImportError:
            self.skipTest("genanki is not installed")
        patcher, ids = self._capture_apkg_ids(genanki)
        with tempfile.TemporaryDirectory() as directory:
            cards = Path(directory, "cards.json")
            cards.write_text(json.dumps([self.card]), encoding="utf-8")
            media = Path(directory, "media")
            media.mkdir()
            (media / "aufgeben.jpg").touch()
            (media / "aufgeben.mp3").touch()
            output = Path(directory, "out", "cards.apkg")
            repeated_output = Path(directory, "out", "cards-repeated.apkg")
            default_output = Path(directory, "out", "cards-default.apkg")
            with patcher:
                self.assertEqual(generator.export_apkg(self.config, cards, output, media, "Vocabulary"), 1)
                self.assertEqual(
                    generator.export_apkg(self.config, cards, repeated_output, media, "Vocabulary"),
                    1,
                )
                self.assertEqual(
                    generator.export_apkg(
                        dict(self.config, note_type="basic"),
                        cards,
                        default_output,
                        media,
                    ),
                    1,
                )

            for package_path in (output, repeated_output, default_output):
                with self.subTest(package=package_path.name):
                    self.assertTrue(package_path.is_file())
                    self.assertGreater(package_path.stat().st_size, 0)
            self.assertEqual(ids["deck_names"], ["Vocabulary", "Vocabulary", "Generated Deck"])
            self.assertEqual(ids["deck_ids"][0], ids["deck_ids"][1])
            self.assertNotEqual(ids["deck_ids"][0], ids["deck_ids"][2])
            self.assertEqual(ids["model_ids"][0], ids["model_ids"][1])
            self.assertEqual(ids["model_ids"][0], ids["model_ids"][2])
            self.assertEqual(ids["model_names"], ["Test Vocabulary"] * 3)
            self.assertTrue(all(type(value) is int for value in ids["deck_ids"] + ids["model_ids"]))
            self.assertTrue(set(ids["deck_ids"]).isdisjoint(ids["model_ids"]))
            self.assertTrue(all(type(guid) is str for guid in ids["note_guids"]))
            self.assertEqual(ids["note_guids"][0], ids["note_guids"][1])
            self.assertEqual(ids["note_guids"][0], ids["note_guids"][2])
            self.assertEqual(ids["model_fields"][0], [field["name"] for field in self.config["fields"]])
            self.assertEqual(len(ids["note_fields"][0]), len(self.config["fields"]))

    def test_apkg_guid_is_stable_across_content_and_deck_changes(self):
        import genanki

        updated_card = dict(self.card, Term="verändern")
        patcher, ids = self._capture_apkg_ids(genanki)
        with tempfile.TemporaryDirectory() as directory:
            first_cards = Path(directory, "first.json")
            first_cards.write_text(json.dumps([self.card]), encoding="utf-8")
            updated_cards = Path(directory, "updated.json")
            updated_cards.write_text(json.dumps([updated_card]), encoding="utf-8")
            with patcher:
                generator.export_apkg(
                    self.config,
                    first_cards,
                    Path(directory, "first.apkg"),
                    deck_name="Vocabulary",
                )
                generator.export_apkg(
                    self.config,
                    updated_cards,
                    Path(directory, "updated.apkg"),
                    deck_name="Other Deck",
                )

        expected_guid = genanki.guid_for(
            generator.note_identity_payload(self.config, self.card)
        )
        self.assertEqual(ids["note_guids"], [expected_guid, expected_guid])
        self.assertEqual(ids["note_fields"][0][0], "aufgeben")
        self.assertEqual(ids["note_fields"][1][0], "verändern")
        self.assertEqual(
            ids["model_fields"],
            [[field["name"] for field in self.config["fields"]]] * 2,
        )
        self.assertNotIn("_note_id", ids["model_fields"][0])
        self.assertNotIn(self.card["_note_id"], ids["note_fields"][0])

    def test_apkg_guid_distinguishes_note_ids(self):
        import genanki

        second_card = dict(self.card, _note_id="test-note-002")
        patcher, ids = self._capture_apkg_ids(genanki)
        with tempfile.TemporaryDirectory() as directory:
            cards_path = Path(directory, "cards.json")
            cards_path.write_text(json.dumps([self.card, second_card]), encoding="utf-8")
            with patcher:
                generator.export_apkg(
                    self.config,
                    cards_path,
                    Path(directory, "cards.apkg"),
                )

        self.assertEqual(len(ids["note_guids"]), 2)
        self.assertNotEqual(ids["note_guids"][0], ids["note_guids"][1])
        self.assertEqual(ids["note_fields"][0], ids["note_fields"][1])

    def test_apkg_model_identity_uses_only_model_key(self):
        try:
            import genanki
        except ImportError:
            self.skipTest("genanki is not installed")
        reordered_fields = [dict(field) for field in reversed(self.config["fields"])]
        exports = [
            (self.config, "Vocabulary", "vocabulary.apkg"),
            (self.config, "Scientific Concepts", "scientific-concepts.apkg"),
            (self.config, "Vocabulary", "vocabulary-repeat.apkg"),
            (dict(self.config, model_name="Renamed Model"), "Vocabulary", "renamed-model.apkg"),
            (dict(self.config, model_key="separate-vocabulary"), "Vocabulary", "separate-model.apkg"),
            (dict(self.config, note_type="basic"), "Vocabulary", "basic.apkg"),
            (dict(self.config, fields=reordered_fields), "Vocabulary", "reordered-fields.apkg"),
        ]
        patcher, ids = self._capture_apkg_ids(genanki)
        with tempfile.TemporaryDirectory() as directory:
            cards_path = Path(directory, "cards.json")
            cards_path.write_text(json.dumps([self.card]), encoding="utf-8")
            package_paths = []
            with patcher:
                for config, deck_name, filename in exports:
                    output_path = Path(directory, filename)
                    generator.export_apkg(config, cards_path, output_path, deck_name=deck_name)
                    package_paths.append(output_path)

            for package_path in package_paths:
                with self.subTest(package=package_path.name):
                    self.assertTrue(package_path.is_file())
                    self.assertGreater(package_path.stat().st_size, 0)

        model_id = ids["model_ids"][0]
        self.assertEqual(ids["model_ids"][1], model_id)
        self.assertEqual(ids["model_ids"][2], model_id)
        self.assertEqual(ids["model_ids"][3], model_id)
        self.assertNotEqual(ids["model_ids"][4], model_id)
        self.assertEqual(ids["model_ids"][5], model_id)
        self.assertEqual(ids["model_ids"][6], model_id)
        self.assertEqual(ids["note_guids"][0], ids["note_guids"][1])
        self.assertEqual(ids["note_guids"][0], ids["note_guids"][2])
        self.assertEqual(ids["note_guids"][0], ids["note_guids"][3])
        self.assertNotEqual(ids["note_guids"][0], ids["note_guids"][4])
        self.assertEqual(ids["note_guids"][0], ids["note_guids"][5])
        self.assertEqual(ids["note_guids"][0], ids["note_guids"][6])
        self.assertEqual(ids["model_names"][:3], ["Test Vocabulary"] * 3)
        self.assertEqual(ids["model_names"][3], "Renamed Model")
        self.assertEqual(ids["deck_names"][:3], ["Vocabulary", "Scientific Concepts", "Vocabulary"])
        self.assertEqual(ids["deck_ids"][0], ids["deck_ids"][2])
        self.assertNotEqual(ids["deck_ids"][0], ids["deck_ids"][1])
        self.assertTrue(all(type(value) is int for value in ids["deck_ids"] + ids["model_ids"]))
        self.assertTrue(
            all(
                generator.MODEL_ID_PREFIX <= value < generator.DECK_ID_PREFIX
                for value in ids["model_ids"]
            )
        )
        self.assertTrue(all(generator.DECK_ID_PREFIX <= value < (1 << 63) for value in ids["deck_ids"]))
        self.assertTrue(set(ids["deck_ids"]).isdisjoint(ids["model_ids"]))

    def test_basic_and_cloze_model_keys_produce_distinct_model_ids(self):
        try:
            import genanki
        except ImportError:
            self.skipTest("genanki is not installed")
        cloze_config = json.loads((ROOT / "examples/cloze.config.json").read_text(encoding="utf-8"))
        patcher, ids = self._capture_apkg_ids(genanki)
        with tempfile.TemporaryDirectory() as directory:
            basic_cards = Path(directory, "basic.json")
            basic_cards.write_text(json.dumps([self.card]), encoding="utf-8")
            cloze_cards = Path(directory, "cloze.jsonl")
            cloze_cards.write_text(
                json.dumps({
                    "_note_id": "cloze-model-test-001",
                    "Text": "Er {{c1::gibt nicht auf}}.",
                    "Hint": "Не сдаваться",
                }) + "\n",
                encoding="utf-8",
            )
            with patcher:
                generator.export_apkg(self.config, basic_cards, Path(directory, "basic.apkg"))
                generator.export_apkg(cloze_config, cloze_cards, Path(directory, "cloze.apkg"))

        self.assertNotEqual(ids["model_ids"][0], ids["model_ids"][1])

    def test_apkg_cloze_export(self):
        try:
            import genanki
        except ImportError:
            self.skipTest("genanki is not installed")
        config = json.loads((ROOT / "examples/cloze.config.json").read_text(encoding="utf-8"))
        patcher, ids = self._capture_apkg_ids(genanki)
        with tempfile.TemporaryDirectory() as directory:
            cards = Path(directory, "cards.jsonl")
            cards.write_text(
                json.dumps({
                    "_note_id": "cloze-export-001",
                    "Text": "Er {{c1::gibt nicht auf}}.",
                    "Hint": "Не сдаваться",
                }) + "\n",
                encoding="utf-8",
            )
            output = Path(directory, "cards.apkg")
            with patcher:
                self.assertEqual(generator.export_apkg(config, cards, output), 1)
            self.assertTrue(output.is_file())
            self.assertGreater(output.stat().st_size, 0)
            self.assertEqual(len(ids["deck_ids"]), 1)
            self.assertEqual(len(ids["model_ids"]), 1)
            self.assertTrue(type(ids["deck_ids"][0]) is int)
            self.assertTrue(type(ids["model_ids"][0]) is int)
            self.assertTrue(set(ids["deck_ids"]).isdisjoint(ids["model_ids"]))
            self.assertEqual(len(ids["note_guids"]), 1)
            self.assertTrue(type(ids["note_guids"][0]) is str)

    def test_custom_html_cli_generates_required_template_files(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path, _ = self._custom_html_files(directory)
            output_root = Path(directory, "generated")
            with patch(
                "sys.argv",
                ["generator.py", "generate", str(config_path), "--output", str(output_root)],
            ):
                generator.main()

            output = output_root / "Vocabulary"
            self.assertEqual(
                {path.name for path in output.iterdir()},
                {"front.html", "back.html", "styling.css", "INSTALL.txt"},
            )
            self.assertEqual(
                (output / "front.html").read_text(encoding="utf-8"),
                "<main>{{Lemma}}</main>\n",
            )
            self.assertEqual(
                (output / "back.html").read_text(encoding="utf-8"),
                "<main>{{MeaningEN}}</main>\n",
            )

    def test_custom_html_preserves_template_html_without_javascript(self):
        front = "<article>\r\n  {{Lemma}}\r\n</article>\r\n"
        back = "<section>{{MeaningEN}}</section>\n"
        with tempfile.TemporaryDirectory() as directory:
            config_path, config = self._custom_html_files(
                directory, front=front, back=back
            )
            output = generator.generate_custom_html(
                config, config_path, Path(directory, "generated")
            )
            self.assertEqual((output / "front.html").read_bytes(), front.encode("utf-8"))
            self.assertEqual((output / "back.html").read_bytes(), back.encode("utf-8"))
            self.assertFalse((output / "javascript.js").exists())
            self.assertNotIn(
                "<script", (output / "front.html").read_text(encoding="utf-8")
            )

    def test_custom_html_embeds_and_preserves_javascript_source(self):
        javascript = 'const marker = "</script>";\nwindow.testMarker = marker;'
        with tempfile.TemporaryDirectory() as directory:
            config_path, config = self._custom_html_files(
                directory, javascript=javascript
            )
            output = generator.generate_custom_html(
                config, config_path, Path(directory, "generated")
            )
            for name in ("front.html", "back.html"):
                result = (output / name).read_text(encoding="utf-8")
                self.assertIn("data-atg-initialized", result)
                self.assertIn("window.AnkiTemplate.bindOnce", result)
                self.assertIn('const marker = "<\\/script>";', result)
                self.assertEqual(result.count("<script>"), 1)
                self.assertEqual(result.count("</script>"), 1)
            self.assertEqual(
                (output / "javascript.js").read_text(encoding="utf-8"),
                javascript,
            )

    def test_custom_html_accepts_nested_conditions_filters_and_special_fields(self):
        front = (
            "{{#Lemma}}<h1>{{text:Lemma}}</h1>"
            "{{^ExampleDE}}<p>Empty</p>{{/ExampleDE}}{{/Lemma}}"
        )
        back = "{{FrontSide}}{{#Tags}}{{Tags}}{{/Tags}}{{type:MeaningEN}}"
        with tempfile.TemporaryDirectory() as directory:
            config_path, config = self._custom_html_files(
                directory, front=front, back=back
            )
            _, resources = generator.validate_custom_html_config(config, config_path)
            self.assertEqual(
                generator.validate_custom_html(
                    config, "front.html", resources["front_template"], [
                        field["name"] for field in config["fields"]
                    ]
                ),
                [],
            )
            self.assertEqual(
                generator.validate_custom_html(
                    config, "back.html", resources["back_template"], [
                        field["name"] for field in config["fields"]
                    ]
                ),
                [],
            )
            self.assertEqual(
                generator.validate_custom_html(
                    config,
                    "front.html",
                    "{{text:cloze:Lemma}}",
                    [field["name"] for field in config["fields"]],
                ),
                [],
            )

    def test_custom_html_rejects_unknown_fields_and_field_case_mismatches(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path, config = self._custom_html_files(
                directory, front="<main>{{Missing}}</main>"
            )
            names, resources = generator.validate_custom_html_config(config, config_path)
            with self.assertRaisesRegex(ValueError, "unknown field 'Missing'"):
                generator.validate_custom_html(
                    config, "front.html", resources["front_template"], names
                )

            with self.assertRaisesRegex(ValueError, "incorrect case.*'Lemma'"):
                generator.validate_custom_html(
                    config, "front.html", "<main>{{lemma}}</main>", names
                )

    def test_custom_html_rejects_mismatched_and_unclosed_conditions(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path, config = self._custom_html_files(directory)
            names, _ = generator.validate_custom_html_config(config, config_path)
            with self.assertRaisesRegex(ValueError, "does not match"):
                generator.validate_custom_html(
                    config,
                    "front.html",
                    "{{#Lemma}}{{/MeaningEN}}",
                    names,
                )
            with self.assertRaisesRegex(ValueError, "unclosed conditional"):
                generator.validate_custom_html(
                    config, "front.html", "{{^Lemma}}missing close", names
                )

    def test_custom_html_rejects_frontside_on_front(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path, config = self._custom_html_files(
                directory, front="<main>{{FrontSide}}</main>"
            )
            names, resources = generator.validate_custom_html_config(config, config_path)
            with self.assertRaisesRegex(ValueError, "FrontSide is only allowed"):
                generator.validate_custom_html(
                    config, "front.html", resources["front_template"], names
                )

    def test_custom_html_warns_for_unrecognized_template_syntax(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path, config = self._custom_html_files(
                directory, front="{{custom:Lemma}}"
            )
            names, _ = generator.validate_custom_html_config(config, config_path)
            warnings = generator.validate_custom_html(
                config, "front.html", "{{custom:Lemma}}", names
            )
            self.assertEqual(len(warnings), 1)
            self.assertIn("unrecognized Anki template syntax", warnings[0])
            with patch("sys.stderr", new_callable=io.StringIO) as stderr:
                generator.generate_custom_html(
                    config, config_path, Path(directory, "generated")
                )
            self.assertIn("Warning:", stderr.getvalue())

    def test_custom_html_skips_empty_javascript_tags(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path, config = self._custom_html_files(directory, javascript=" \n ")
            output = generator.generate_custom_html(
                config, config_path, Path(directory, "generated")
            )
            self.assertTrue((output / "javascript.js").is_file())
            for name in ("front.html", "back.html"):
                result = (output / name).read_text(encoding="utf-8")
                self.assertNotIn("<script", result)
                self.assertNotIn("</script>", result)

    def test_custom_html_rejects_duplicate_fields_and_missing_resources(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path, config = self._custom_html_files(directory)
            config["fields"].append({"name": "Lemma", "content_hint": "text"})
            with self.assertRaisesRegex(ValueError, "Duplicate field name"):
                generator.validate_custom_html_config(config, config_path)

            config["fields"].pop()
            config["javascript"] = "missing.js"
            with self.assertRaisesRegex(ValueError, "Template resource not found"):
                generator.validate_custom_html_config(config, config_path)

    def test_custom_html_rejects_invalid_json(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory, "template.json")
            config_path.write_text("{invalid", encoding="utf-8")
            with patch(
                "sys.argv", ["generator.py", "generate", str(config_path)]
            ), self.assertRaises(json.JSONDecodeError):
                generator.main()

    def test_custom_html_smoke_example_generates_complete_bundle_via_cli(self):
        example_dir = ROOT / "examples" / "custom_html_smoke"
        with tempfile.TemporaryDirectory() as output_directory:
            output_root = Path(output_directory)
            command = [
                sys.executable,
                str(ROOT / "generator.py"),
                "generate",
                str(example_dir / "template.json"),
                "--output",
                str(output_root),
            ]
            result = subprocess.run(
                command, cwd=ROOT, capture_output=True, text=True, check=True
            )
            output = output_root / "Smoke Test"
            self.assertIn("Generated templates in", result.stdout)
            self.assertEqual(
                {path.name for path in output.iterdir()},
                {
                    "front.html",
                    "back.html",
                    "styling.css",
                    "INSTALL.txt",
                    "javascript.js",
                },
            )

            front = (output / "front.html").read_text(encoding="utf-8")
            back = (output / "back.html").read_text(encoding="utf-8")
            self.assertTrue(
                front.startswith(
                    (example_dir / "front.html").read_text(encoding="utf-8")
                )
            )
            self.assertTrue(
                back.startswith(
                    (example_dir / "back.html").read_text(encoding="utf-8")
                )
            )
            self.assertIn("{{FrontSide}}", back)
            self.assertIn("{{#Definitions}}", back)
            self.assertIn("{{#Examples}}", back)
            self.assertIn("{{^Mnemonics}}", back)
            self.assertIn("{{Tags}}", back)
            self.assertIn("{{Deck}}", back)
            self.assertIn("{{Card}}", back)
            self.assertIn("data-overflow=\"expand\"", back)
            self.assertIn("data-overflow=\"hide\"", back)
            self.assertIn("data-overflow=\"all\"", back)
            self.assertIn("data-item-mode=\"html\"", back)
            self.assertIn("splitFieldValue", back)
            self.assertEqual(
                (output / "styling.css").read_bytes(),
                (example_dir / "styling.css").read_bytes(),
            )
            self.assertEqual(
                (output / "javascript.js").read_bytes(),
                (example_dir / "javascript.js").read_bytes(),
            )
            self.assertEqual(front.count("<script>"), 1)
            self.assertEqual(back.count("<script>"), 1)
            install_text = (output / "INSTALL.txt").read_text(encoding="utf-8")
            for field_name in ("Term", "Definitions", "Examples", "Mnemonics", "Note"):
                self.assertIn(field_name, install_text)

    def test_component_mode_cli_generates_complete_bundle_from_references(self):
        example_dir = ROOT / "examples" / "component_mode"
        config_path = example_dir / "template.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        self.assertNotIn("fields", config)
        with tempfile.TemporaryDirectory() as output_directory:
            command = [
                sys.executable,
                str(ROOT / "generator.py"),
                "generate",
                str(config_path),
                "--output",
                output_directory,
            ]
            result = subprocess.run(
                command, cwd=ROOT, capture_output=True, text=True, check=True
            )
            output = Path(output_directory, "Vocabulary Starter")
            self.assertIn("Generated component template in", result.stdout)
            self.assertEqual(
                {path.name for path in output.iterdir()},
                {
                    "front.html",
                    "back.html",
                    "styling.css",
                    "javascript.js",
                    "INSTALL.txt",
                },
            )
            front = (output / "front.html").read_text(encoding="utf-8")
            back = (output / "back.html").read_text(encoding="utf-8")
            css = (output / "styling.css").read_text(encoding="utf-8")
            javascript = (output / "javascript.js").read_text(encoding="utf-8")
            self.assertIn("{{#Term}}", front)
            self.assertNotIn("{{FrontSide}}", back)
            self.assertEqual(front.count("anki-component-header\""), 1)
            self.assertEqual(back.count("anki-component-header\""), 1)
            self.assertIn('aria-label="Card metadata"', front)
            self.assertIn('{{#POS}}<span class="anki-component-header__item', front)
            self.assertIn('{{#CEFR}}<span class="anki-component-header__item', back)
            self.assertIn("{{#Term}}<aside class=\"anki-back-context", back)
            self.assertEqual(back.count("{{Term}}"), 1)
            self.assertIn('data-display-mode="expand" data-overflow="expand"', back)
            self.assertIn('data-initial-visible="1"', back)
            self.assertIn('data-display-mode="step"', back)
            self.assertIn('data-anki-action-scope="examples"', back)
            for field_name in ("Definitions", "Examples", "Mnemonics"):
                self.assertIn("{{" + field_name + "}}", back)
            self.assertIn('data-display-mode="expand"', back)
            self.assertIn('data-initial-visible="1"', back)
            self.assertIn('data-item-mode="html"', back)
            self.assertIn("anki-component--term", css)
            self.assertIn("anki-component-header", css)
            self.assertIn("anki-back-context--compact", css)
            self.assertIn(".nightMode .anki-component-header", css)
            self.assertIn("@media (max-width: 480px)", css)
            self.assertNotIn("min-height: 68vh", css)
            self.assertNotIn("min-height: 72vh", css)
            self.assertIn("anki-field-list__item--definition", css)
            self.assertIn("anki-field-list__item--example", css)
            self.assertIn("anki-field-list__item--mnemonic", css)
            self.assertIn("window.AnkiTemplate.bindOnce", javascript)
            self.assertIn("configureInteractions", javascript)
            self.assertIn("customActions.replayWord", javascript)
            self.assertIn('"1":"audio.replay"', back)
            self.assertIn("ArrowRight", back)
            self.assertIn("Term", (output / "INSTALL.txt").read_text(encoding="utf-8"))
            self.assertIn("Definitions", (output / "INSTALL.txt").read_text(encoding="utf-8"))
            self.assertIn("POS", (output / "INSTALL.txt").read_text(encoding="utf-8"))
            self.assertIn("CEFR", (output / "INSTALL.txt").read_text(encoding="utf-8"))

    def test_component_back_context_modes_and_legacy_default(self):
        base = {
            "name": "Context Modes",
            "front": [{"type": "term", "field": "Term"}],
            "back": [{"type": "definition_list", "field": "Definition"}],
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            full = generator.generate_component_template(base, root / "legacy")
            full_back = (full / "back.html").read_text(encoding="utf-8")
            self.assertIn("{{FrontSide}}", full_back)
            self.assertNotIn("anki-back-context", full_back)

            none = generator.generate_component_template(
                dict(base, name="None", back_context={"mode": "none"}), root / "none"
            )
            none_back = (none / "back.html").read_text(encoding="utf-8")
            self.assertNotIn("{{FrontSide}}", none_back)
            self.assertNotIn("anki-back-context", none_back)

            primary = generator.generate_component_template(
                dict(
                    base,
                    name="Primary",
                    back_context={"mode": "primary", "field": "Term"},
                ),
                root / "primary",
            )
            primary_back = (primary / "back.html").read_text(encoding="utf-8")
            self.assertNotIn("{{FrontSide}}", primary_back)
            self.assertEqual(primary_back.count("{{Term}}"), 1)
            self.assertIn("anki-back-context--compact", primary_back)

            explicit_full = generator.generate_component_template(
                dict(
                    base,
                    name="Full",
                    back_context={"mode": "full"},
                    header={
                        "enabled": True,
                        "show_on": ["front", "back"],
                        "items": [{"type": "text", "text": "GW", "position": "left"}],
                    },
                ),
                root / "explicit-full",
            )
            explicit_full_back = (explicit_full / "back.html").read_text(encoding="utf-8")
            explicit_full_front = (explicit_full / "front.html").read_text(encoding="utf-8")
            self.assertIn("{{FrontSide}}", explicit_full_back)
            self.assertNotIn("anki-back-context", explicit_full_back)
            self.assertNotIn("anki-component-header", explicit_full_back)
            self.assertEqual(
                explicit_full_front.count('<header class="anki-component-header"'), 1
            )

            front_only = generator.generate_component_template(
                dict(
                    base,
                    name="Front Header",
                    back_context={"mode": "none"},
                    header={
                        "enabled": True,
                        "show_on": ["front"],
                        "items": [{"type": "text", "text": "GW", "position": "left"}],
                    },
                ),
                root / "front-header",
            )
            self.assertNotIn(
                "anki-component-header",
                (front_only / "back.html").read_text(encoding="utf-8"),
            )

    def test_component_display_modes_and_initial_visible_normalization(self):
        base = {
            "name": "Display Modes",
            "front": [{"type": "term", "field": "Term"}],
            "back": [{"type": "definition_list", "field": "Definitions"}],
        }
        cases = [
            ({}, "expand", 1, None),
            ({"display": {"mode": "all"}}, "all", None, None),
            ({"display": {"mode": "limit", "limit": 2}}, "limit", None, 2),
            (
                {"display": {"mode": "expand", "initial_visible": 2, "limit": 4}},
                "expand", 2, 4,
            ),
            ({"display": {"mode": "step"}}, "step", None, None),
            ({"display": {"mode": "expand", "count": 2}}, "expand", 2, None),
            ({"limit": 2, "overflow": "hide"}, "limit", None, 2),
            ({"limit": 2, "overflow": "expand"}, "expand", 2, None),
            ({"limit": "all"}, "all", None, None),
        ]
        for component_options, mode, initial_visible, maximum in cases:
            with self.subTest(component_options=component_options):
                config = dict(base)
                config["back"] = [dict(base["back"][0], **component_options)]
                _, _, back_components, _, _, _ = generator.validate_component_config(config)
                component = back_components[0]
                self.assertEqual(component["display_mode"], mode)
                self.assertEqual(component["initial_visible"], initial_visible)
                self.assertEqual(component["display_limit"], maximum)

    def test_component_mode_term_only_does_not_emit_javascript(self):
        config = {
            "name": "Term Only",
            "front": [{"type": "term", "field": "Term"}],
            "back": [{"type": "term", "field": "Term"}],
        }
        with tempfile.TemporaryDirectory() as directory:
            output = generator.generate_component_template(config, Path(directory))
            self.assertFalse((output / "javascript.js").exists())
            self.assertNotIn(
                "<script",
                (output / "front.html").read_text(encoding="utf-8"),
            )

    def test_component_mode_rejects_fields_list_and_unknown_components(self):
        config = {
            "name": "Invalid",
            "front": [{"type": "term", "field": "Term"}],
            "back": [],
        }
        with self.assertRaisesRegex(ValueError, "inferred from component"):
            generator.validate_component_config(dict(config, fields=[]))
        invalid_component = dict(
            config,
            back=[{"type": "audio", "field": "Audio"}],
        )
        with self.assertRaisesRegex(ValueError, "type.*term"):
            generator.validate_component_config(invalid_component)

    def test_repeatable_runtime_is_added_for_frontside_without_user_javascript(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path, config = self._custom_html_files(
                directory,
                front='<div data-anki-list data-separator="|">{{Lemma}}</div>',
                back="{{FrontSide}}",
            )
            config.pop("javascript", None)
            output = generator.generate_custom_html(
                config, config_path, Path(directory, "generated")
            )
            front = (output / "front.html").read_text(encoding="utf-8")
            back = (output / "back.html").read_text(encoding="utf-8")
            self.assertIn("splitFieldValue", front)
            self.assertIn("splitFieldValue", back)
            self.assertFalse((output / "javascript.js").exists())

    def test_repeatable_runtime_splits_and_displays_items_in_node(self):
        if not shutil.which("node"):
            self.skipTest("node is not installed")
        example_dir = ROOT / "examples" / "custom_html_smoke"
        config = json.loads(
            (example_dir / "template.json").read_text(encoding="utf-8")
        )
        with tempfile.TemporaryDirectory() as directory:
            output = generator.generate_custom_html(
                config,
                example_dir / "template.json",
                Path(directory),
            )
            back = (output / "back.html").read_text(encoding="utf-8")
            embedded = re.search(r"<script>(.*?)</script>", back, re.DOTALL).group(1)
            node_program = r"""
const assert = require("node:assert/strict");
const vm = require("node:vm");
class FakeElement {
  constructor(tagName, attributes, text, html) {
    this.tagName = tagName;
    this.attributes = Object.assign({}, attributes || {});
    this.children = [];
    this.listeners = {};
    this.hidden = false;
    this.disabled = false;
    this.className = "";
    this._text = text || "";
    this._html = html === undefined ? this._text : html;
  }
  getAttribute(name) {
    return Object.prototype.hasOwnProperty.call(this.attributes, name)
      ? this.attributes[name] : null;
  }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  hasAttribute(name) { return Object.prototype.hasOwnProperty.call(this.attributes, name); }
  get firstChild() { return this.children[0] || null; }
  get textContent() {
    return this.children.length
      ? this.children.map((child) => child.textContent).join("") : this._text;
  }
  set textContent(value) {
    this.children = [];
    this._text = String(value);
    this._html = this._text;
  }
  get innerHTML() { return this._html; }
  set innerHTML(value) {
    this.children = [];
    this._html = String(value);
    this._text = this._html;
  }
  appendChild(child) { this.children.push(child); return child; }
  removeChild(child) {
    this.children.splice(this.children.indexOf(child), 1);
    return child;
  }
  addEventListener(eventName, handler) {
    (this.listeners[eventName] || (this.listeners[eventName] = [])).push(handler);
  }
  click() { (this.listeners.click || []).forEach((handler) => handler()); }
  keyDown(key) {
    let prevented = false;
    (this.listeners.keydown || []).forEach((handler) => handler({
      key, preventDefault() { prevented = true; }
    }));
    return prevented;
  }
  querySelector(selector) {
    const matches = (node) => selector[0] === "."
      ? node.className.split(/\s+/).includes(selector.slice(1))
      : selector[0] === "[" && node.hasAttribute(selector.slice(1, -1));
    const pending = this.children.slice();
    while (pending.length) {
      const node = pending.shift();
      if (matches(node)) return node;
      pending.push(...node.children);
    }
    return null;
  }
}
function makeList(attributes, value, html) {
  const element = new FakeElement("div", attributes, html ? "" : value, html ? value : undefined);
  element.setAttribute("data-anki-list", "");
  return element;
}
const all = makeList({
  "data-separator": "||", "data-overflow": "all",
  "data-item-style": "definition"
}, " first || second\\||part ||  || ");
const hidden = makeList({
  "data-separator": ";", "data-overflow": "hide",
  "data-max-items": "2", "data-item-style": "example"
}, "one;two;three");
const expanded = makeList({
  "data-separator": "|", "data-overflow": "expand",
  "data-max-items": "1", "data-item-style": "mnemonic"
}, "alpha|beta|gamma");
const htmlItems = makeList({
  "data-separator": "||", "data-overflow": "all",
  "data-item-mode": "html", "data-item-style": "example"
}, "<strong>first</strong>||<em>second</em>", true);
const defaultExpand = makeList({
  "data-display-mode": "expand", "data-initial-visible": "1",
  "data-display-limit": "2", "data-item-style": "definition"
}, "one|two|three");
const limited = makeList({
  "data-display-mode": "limit", "data-display-limit": "2",
  "data-item-style": "example"
}, "one|two|three");
const stepA = makeList({
  "data-display-mode": "step", "data-item-label": "Definition"
}, "first|second|third");
const stepB = makeList({
  "data-display-mode": "step", "data-item-label": "Example"
}, "alpha|beta");
const lists = [all, hidden, expanded, htmlItems, defaultExpand, limited, stepA, stepB];
const smokeButton = new FakeElement("button", {
  "aria-controls": "smoke-panel", "aria-expanded": "false"
});
const smokePanel = new FakeElement("span");
smokePanel.hidden = true;
global.window = globalThis;
global.document = {
  currentScript: new FakeElement("script"),
  querySelectorAll: (selector) => selector === "[data-anki-list]" ? lists : [smokeButton],
  getElementById: () => smokePanel,
  createElement: (tagName) => new FakeElement(tagName)
};
vm.runInThisContext(__RUNTIME__);
function renderedItems(container) { return container.children[0].children; }
assert.deepEqual(renderedItems(all).map((item) => item.textContent), ["first", "second||part"]);
assert.equal(renderedItems(all)[0].className, "anki-field-list__item anki-field-list__item--definition");
assert.deepEqual(renderedItems(hidden).map((item) => item.textContent), ["one", "two"]);
assert.equal(renderedItems(hidden)[0].className, "anki-field-list__item anki-field-list__item--example");
assert.equal(renderedItems(expanded).length, 3);
assert.equal(renderedItems(expanded)[0].className, "anki-field-list__item anki-field-list__item--mnemonic");
assert.equal(renderedItems(expanded)[1].hidden, true);
assert.deepEqual(renderedItems(defaultExpand).map((item) => item.textContent), ["one", "two"]);
assert.equal(renderedItems(defaultExpand)[0].hidden, false);
assert.equal(renderedItems(defaultExpand)[1].hidden, true);
assert.equal(defaultExpand.children[1].textContent, "Show 1 more");
assert.deepEqual(renderedItems(limited).map((item) => item.textContent), ["one", "two"]);
assert.equal(limited.children.length, 1);
assert.deepEqual(renderedItems(stepA).map((item) => item.hidden), [false, true, true]);
const navA = stepA.children[1];
const previousA = navA.querySelector("[data-anki-list-step-previous]");
const nextA = navA.querySelector("[data-anki-list-step-next]");
const positionA = navA.querySelector("[data-anki-list-step-position]");
const navB = stepB.children[1];
assert.equal(positionA.textContent, "Definition 1 / 3");
assert.equal(previousA.disabled, true);
assert.equal(nextA.disabled, false);
assert.equal(previousA.getAttribute("aria-label"), "Previous definition");
assert.equal(nextA.getAttribute("aria-label"), "Next definition");
nextA.click();
assert.equal(positionA.textContent, "Definition 2 / 3");
assert.deepEqual(renderedItems(stepA).map((item) => item.hidden), [true, false, true]);
assert.equal(navB.querySelector("[data-anki-list-step-position]").textContent, "Example 1 / 2");
assert.equal(navA.keyDown("ArrowRight"), true);
assert.equal(positionA.textContent, "Definition 3 / 3");
assert.equal(nextA.disabled, true);
assert.equal(navA.keyDown("ArrowLeft"), true);
assert.equal(positionA.textContent, "Definition 2 / 3");
const toggle = expanded.children[1];
toggle.click();
assert.equal(renderedItems(expanded)[1].hidden, false);
assert.equal(toggle.getAttribute("aria-expanded"), "true");
toggle.click();
assert.equal(renderedItems(expanded)[1].hidden, true);
assert.deepEqual(
  renderedItems(htmlItems).map((item) => item.innerHTML),
  ["<strong>first</strong>", "<em>second</em>"]
);
smokeButton.click();
assert.equal(smokePanel.hidden, false);
assert.equal(smokeButton.getAttribute("aria-expanded"), "true");
window.AnkiTemplate.renderFieldLists(document);
assert.equal(toggle.listeners.click.length, 1);
document.currentScript = new FakeElement("script");
vm.runInThisContext(__RUNTIME__);
assert.equal(toggle.listeners.click.length, 1);
assert.equal(smokeButton.listeners.click.length, 1);
assert.equal(nextA.listeners.click.length, 1);
assert.equal(navA.listeners.keydown.length, 1);
"""
            node_program = node_program.replace("__RUNTIME__", json.dumps(embedded))
            result = subprocess.run(
                ["node", "-e", node_program],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_interaction_layer_dispatches_actions_and_reinitializes_safely(self):
        if not shutil.which("node"):
            self.skipTest("node is not installed")
        runtime = (
            generator.ANKI_TEMPLATE_JS_BOOTSTRAP
            + generator.INTERACTION_RUNTIME_JS
            + generator.FIELD_LIST_RENDERER_JS
        )
        node_program = r"""
const assert = require("node:assert/strict");
const vm = require("node:vm");
class FakeElement {
  constructor(tagName, attributes, text) {
    this.tagName = tagName.toLowerCase();
    this.attributes = Object.assign({}, attributes || {});
    this.children = [];
    this.listeners = {};
    this.className = this.attributes.class || "";
    this._text = text || "";
    this._html = this._text;
    this.hidden = false;
    this.disabled = false;
    this.parentNode = null;
  }
  getAttribute(name) { return Object.hasOwn(this.attributes, name) ? this.attributes[name] : null; }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  hasAttribute(name) { return Object.hasOwn(this.attributes, name); }
  get firstChild() { return this.children[0] || null; }
  get textContent() { return this.children.length ? this.children.map((child) => child.textContent).join("") : this._text; }
  set textContent(value) { this.children = []; this._text = String(value); this._html = this._text; }
  get innerHTML() { return this._html; }
  set innerHTML(value) { this.children = []; this._html = String(value); this._text = this._html; }
  appendChild(child) { child.parentNode = this; this.children.push(child); return child; }
  removeChild(child) { this.children.splice(this.children.indexOf(child), 1); child.parentNode = null; return child; }
  addEventListener(name, handler) { (this.listeners[name] || (this.listeners[name] = [])).push(handler); }
  click() { if (!this.disabled) (this.listeners.click || []).forEach((handler) => handler({ target: this })); }
  matches(selector) {
    if (selector[0] === ".") return this.className.split(/\s+/).includes(selector.slice(1));
    if (selector[0] === "[") {
      const attr = selector.slice(1, selector.indexOf("]")).split("=")[0].replace(/['\"]|\s/g, "");
      return this.hasAttribute(attr);
    }
    return this.tagName === selector.toLowerCase();
  }
  querySelectorAll(selector) {
    const result = [];
    const pending = this.children.slice();
    while (pending.length) {
      const node = pending.shift();
      if (node.matches(selector)) result.push(node);
      pending.push(...node.children);
    }
    return result;
  }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
  closest(selector) {
    const selectors = selector.split(",").map((part) => part.trim());
    for (let node = this; node; node = node.parentNode) {
      if (selectors.some((part) => {
        if (part.startsWith("[contenteditable]")) return node.hasAttribute("contenteditable") && node.getAttribute("contenteditable") !== "false";
        return node.matches(part);
      })) return node;
    }
    return null;
  }
  keyDown(key, options) {
    const event = Object.assign({ key, target: this, ctrlKey: false, altKey: false, shiftKey: false, cancelable: true, defaultPrevented: false, preventDefault() { this.defaultPrevented = true; } }, options || {});
    (this.listeners.keydown || []).forEach((handler) => handler(event));
    return event;
  }
}
class FakeDocument extends FakeElement {
  constructor() { super("document"); }
  createElement(tag) { return new FakeElement(tag); }
  dispatchKey(key, options) { return this.keyDown(key, Object.assign({ target: this }, options || {})); }
  replaceChildren(...children) { this.children = []; children.forEach((child) => this.appendChild(child)); }
}
function makeList(scope, value) {
  return new FakeElement("div", {
    "data-anki-list": "", "data-separator": "|", "data-display-mode": "step",
    "data-item-label": scope, "data-item-style": "example", "data-item-mode": "text",
    "data-anki-action-scope": scope
  }, value);
}
function makeCard(side, lists, replay) {
  const root = new FakeElement("main", { class: "anki-component-card--" + side });
  lists.forEach((list) => root.appendChild(list));
  if (replay) root.appendChild(replay);
  return root;
}
const document = new FakeDocument();
global.document = document;
global.window = globalThis;
window.innerHeight = 500;
let scrollDelta = 0;
window.scrollBy = (amount) => { scrollDelta += typeof amount === "number" ? amount : amount.top; };
let customReplayCount = 0;
window.customActions = { replayWord() { customReplayCount += 1; } };
let preservedUserActionCount = 0;
window.userJs1 = function () { preservedUserActionCount += 1; };
let audioReplayCount = 0;
const replay = new FakeElement("button", { class: "replay-button" });
replay.addEventListener("click", () => { audioReplayCount += 1; });
const examples = makeList("examples", "one|two|three|four");
const definitions = makeList("definitions", "first|second");
document.replaceChildren(makeCard("back", [examples, definitions], replay));
vm.runInThisContext(__RUNTIME__);
const config = {
  keyboard: [
    { key: "ArrowRight", action: "examples.next", ctrl: false, alt: false, shift: false, prevent_default: false },
    { key: "ArrowLeft", action: "examples.previous", ctrl: false, alt: false, shift: false, prevent_default: false },
    { key: "r", action: "custom.replayWord", ctrl: true, alt: false, shift: false, prevent_default: true },
    { key: "x", action: "audio.replay", ctrl: false, alt: false, shift: false, prevent_default: false },
    { key: "ArrowDown", action: "card.scroll_down", ctrl: false, alt: false, shift: false, prevent_default: true }
  ],
  user_actions: { "1": "audio.replay", "2": "examples.next", "3": "definitions.next", "4": "custom.missing" }
};
window.AnkiTemplate.configureInteractions(config);
const api = window.AnkiTemplate;
const examplesPosition = examples.querySelector("[data-anki-list-step-position]");
const definitionsPosition = definitions.querySelector("[data-anki-list-step-position]");
assert.ok(api.getAvailableActions().includes("examples.next"));
assert.ok(api.getAvailableActions().includes("definitions.previous"));
assert.equal(document.listeners.keydown.length, 1);
document.dispatchKey("ArrowRight");
assert.equal(examplesPosition.textContent, "examples 2 / 4");
assert.equal(definitionsPosition.textContent, "definitions 1 / 2");
const input = new FakeElement("input");
document.dispatchKey("ArrowRight", { target: input });
assert.equal(examplesPosition.textContent, "examples 2 / 4");
const combo = document.dispatchKey("r", { ctrlKey: true });
assert.equal(customReplayCount, 1);
assert.equal(combo.defaultPrevented, true);
document.dispatchKey("x");
assert.equal(audioReplayCount, 1);
const scroll = document.dispatchKey("ArrowDown");
assert.equal(scrollDelta, 350);
assert.equal(scroll.defaultPrevented, true);
window.userJs1();
assert.equal(preservedUserActionCount, 1);
assert.equal(audioReplayCount, 1);
window.userJs2();
assert.equal(examplesPosition.textContent, "examples 3 / 4");
window.userJs3();
assert.equal(definitionsPosition.textContent, "definitions 2 / 2");
assert.doesNotThrow(() => window.userJs4());

// Re-evaluating the layer and reconfiguring a reused WebView keeps one key listener.
vm.runInThisContext(__RUNTIME__);
window.AnkiTemplate.configureInteractions(config);
assert.equal(document.listeners.keydown.length, 1);
document.dispatchKey("ArrowRight");
assert.equal(examplesPosition.textContent, "examples 4 / 4");

// New card nodes receive actions; FrontSide copies resolve to the active Back instance.
const frontExamples = makeList("examples", "front one|front two");
const backExamples = makeList("examples", "back one|back two|back three");
const newDefinitions = makeList("definitions", "only definition");
document.replaceChildren(
  makeCard("front", [frontExamples]),
  makeCard("back", [backExamples, newDefinitions])
);
api.renderFieldLists(document);
api.configureInteractions(config);
const frontPosition = frontExamples.querySelector("[data-anki-list-step-position]");
const backPosition = backExamples.querySelector("[data-anki-list-step-position]");
document.dispatchKey("ArrowRight");
assert.equal(frontPosition.textContent, "examples 1 / 2");
assert.equal(backPosition.textContent, "examples 2 / 3");
assert.equal(document.listeners.keydown.length, 1);
""";
        node_program = node_program.replace("__RUNTIME__", json.dumps(runtime))
        result = subprocess.run(
            ["node", "-e", node_program],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_generate_and_validate_examples(self):
        config = json.loads((ROOT / "config.example.json").read_text(encoding="utf-8"))
        card = json.loads((ROOT / "examples/card.example.json").read_text(encoding="utf-8"))
        self.assertTrue(generator.validate_card_data(config, card))


if __name__ == "__main__":
    unittest.main()
