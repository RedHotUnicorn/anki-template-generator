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

    def test_requires_typed_mappings(self):
        config = {"fields": {"term": "Term", "definition": "Definition", "context": "Context", "examples": "Examples"}}
        with self.assertRaises(ValueError):
            generator.build_templates(config)

    def test_rejects_unsupported_types(self):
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
