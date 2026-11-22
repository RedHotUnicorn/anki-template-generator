import unittest

import generator


class GeneratorTests(unittest.TestCase):
    def setUp(self):
        self.config = {
            "random_example": True,
            "fields": {
                "term": {"field": "TermJSON", "type": "term"},
                "definition": {"field": "DefinitionsJSON", "type": "plain_text_list"},
                "context": {"field": "ContextJSON", "type": "plain_text_list"},
                "examples": {"field": "ExamplesJSON", "type": "examples"},
            },
        }

    def valid_card(self):
        return {
            "TermJSON": {"text": "aufgeben", "audio": "aufgeben.mp3"},
            "DefinitionsJSON": ["Перестать пытаться.", "Отказаться от обязательства."],
            "ContextJSON": ["О работе или учёбе"],
            "ExamplesJSON": [{"text": "Er gibt nicht auf.", "translation": "Он не сдаётся.", "audio": None}],
        }

    def test_builds_all_sections(self):
        front, back, css = generator.build_templates(self.config)
        self.assertIn("gw-term-json", front)
        self.assertIn("{{TermJSON}}", front)
        self.assertIn("gw-definition-list", back)
        self.assertIn("{{DefinitionsJSON}}", back)
        self.assertIn("gw-context-list", back)
        self.assertIn("gw-random-example", back)
        self.assertIn("selected.text", back)
        self.assertIn(".gw-example", css)

    def test_valid_card_data(self):
        generator.validate_config(self.config)
        self.assertTrue(generator.validate_card_data(self.config, self.valid_card()))

    def test_term_and_definition_are_required(self):
        generator.validate_config(self.config)
        card = self.valid_card()
        del card["TermJSON"]
        del card["DefinitionsJSON"]
        with self.assertRaises(ValueError) as error:
            generator.validate_card_data(self.config, card)
        self.assertIn("Missing required field 'TermJSON'", str(error.exception))
        self.assertIn("Missing required field 'DefinitionsJSON'", str(error.exception))

    def test_rejects_empty_definition_list(self):
        generator.validate_config(self.config)
        card = self.valid_card()
        card["DefinitionsJSON"] = []
        with self.assertRaises(ValueError):
            generator.validate_card_data(self.config, card)

    def test_rejects_unsupported_definition_type(self):
        config = dict(self.config)
        config["fields"] = dict(self.config["fields"])
        config["fields"]["definition"] = {"field": "Definition", "type": "html"}
        with self.assertRaises(ValueError):
            generator.build_templates(config)

    def test_random_example_must_be_boolean(self):
        config = dict(self.config)
        config["random_example"] = "yes"
        with self.assertRaises(ValueError):
            generator.build_templates(config)


if __name__ == "__main__":
    unittest.main()
