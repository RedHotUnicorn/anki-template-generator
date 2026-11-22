import json
import tempfile
import unittest
from pathlib import Path

import generator


class GeneratorTests(unittest.TestCase):
    def setUp(self):
        self.config = {
            "random_example": True,
            "fields": {
                "term": "Term",
                "term_audio": "TermAudio",
                "definition": "Definition",
                "context": "Context",
                "examples_json": "ExamplesJSON",
            },
        }

    def test_builds_front_back_and_css(self):
        front, back, css = generator.build_templates(self.config)
        self.assertIn("{{Term}}", front)
        self.assertIn("{{Definition}}", back)
        self.assertIn("gw-examples-json", back)
        self.assertIn("gw-random-example", back)
        self.assertIn("Math.floor(Math.random()", back)
        self.assertIn(".gw-example", css)

    def test_requires_examples_json_mapping(self):
        config = {"fields": {"term": "Term", "definition": "Definition", "context": "Context"}}
        with self.assertRaises(ValueError):
            generator.build_templates(config)

    def test_random_example_must_be_boolean(self):
        config = dict(self.config)
        config["random_example"] = "yes"
        with self.assertRaises(ValueError):
            generator.build_templates(config)


if __name__ == "__main__":
    unittest.main()
