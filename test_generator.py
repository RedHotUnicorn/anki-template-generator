import hashlib
import io
import json
from html.parser import HTMLParser
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import generator

ROOT = Path(__file__).parent
BASELINE_DIR = ROOT / "tests" / "fixtures" / "baseline"


def _card_scope_selector(test_case, markup):
    match = re.search(
        r'<main class="anki-component-card anki-component-card--(?:front|back) (atg-scope-[0-9a-f]{16})">',
        markup,
    )
    test_case.assertIsNotNone(match, "generated card root should include its CSS scope class")
    return ".anki-component-card." + match.group(1)


class GeneratorTests(unittest.TestCase):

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





























    def test_generate_all_recursively_preserves_subdirectories_and_continues_after_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "templates"
            first_dir = source / "words"
            nested_dir = source / "ideas" / "philosophy"
            first_dir.mkdir(parents=True)
            nested_dir.mkdir(parents=True)
            for path, name, field in (
                (first_dir / "template.json", "Words", "Term"),
                (nested_dir / "template.json", "Ideas", "Idea"),
            ):
                path.write_text(json.dumps({
                    "schema_version": 3, "name": name,
                    "front": [{"type": "term", "field": field}],
                    "back": [{"type": "term", "field": field}],
                }), encoding="utf-8")
            (source / "broken.json").write_text("{invalid", encoding="utf-8")
            output = root / ".generated"
            from anki_template_generator.cli import generate_all_configs

            succeeded, failed = generate_all_configs(source, output)
            self.assertEqual(len(succeeded), 2)
            self.assertEqual(len(failed), 1)
            self.assertTrue((output / "words" / "Words" / "front.html").is_file())
            self.assertTrue((output / "ideas" / "philosophy" / "Ideas" / "front.html").is_file())
            combined_css = (output / "combined.css").read_text(encoding="utf-8")
            self.assertIn("ATG template stylesheet: words/Words", combined_css)
            self.assertIn("ATG template stylesheet: ideas/philosophy/Ideas", combined_css)
            install_text = (output / "words" / "Words" / "INSTALL.txt").read_text(
                encoding="utf-8"
            )
            self.assertIn("Batch generation note:", install_text)

    def test_generate_all_can_disable_combined_stylesheet(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "templates"
            source.mkdir()
            config = {
                "schema_version": 3,
                "name": "Words",
                "front": [{"type": "term", "field": "Term"}],
                "back": [{"type": "term", "field": "Term"}],
            }
            (source / "template.json").write_text(json.dumps(config), encoding="utf-8")
            output = root / ".generated"
            with patch("sys.argv", [
                "generator.py", "generate-all", str(source), "--output", str(output)
            ]):
                generator.main()
            self.assertTrue((output / "combined.css").is_file())
            install_path = output / "Words" / "INSTALL.txt"
            self.assertIn("Batch generation note:", install_path.read_text(encoding="utf-8"))

            with patch("sys.argv", [
                "generator.py", "generate-all", str(source),
                "--output", str(output), "--no-combined-css"
            ]):
                generator.main()
            self.assertTrue((output / "Words" / "styling.css").is_file())
            self.assertFalse((output / "combined.css").exists())
            self.assertNotIn(
                "Batch generation note:", install_path.read_text(encoding="utf-8")
            )

    def test_generate_all_cli_returns_nonzero_and_reports_errors_on_stderr(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "templates"
            source.mkdir()
            (source / "bad.json").write_text("{invalid", encoding="utf-8")
            with patch("sys.argv", [
                "generator.py", "generate-all", str(source),
                "--output", str(root / ".generated")
            ]), patch("sys.stdout", new_callable=io.StringIO) as stdout, patch(
                "sys.stderr", new_callable=io.StringIO
            ) as stderr:
                with self.assertRaises(SystemExit) as error:
                    generator.main()
            self.assertEqual(error.exception.code, 1)
            self.assertIn("Error", stderr.getvalue())
            self.assertIn("Batch generation completed with errors.\n", stderr.getvalue())
            self.assertNotIn("Error", stdout.getvalue())
            self.assertNotIn(r"\\n", stderr.getvalue())

    def test_generate_all_rejects_output_name_collisions_before_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "templates"
            group = source / "words"
            group.mkdir(parents=True)
            template = {
                "schema_version": 3,
                "name": "Shared Name",
                "front": [{"type": "term", "field": "Term"}],
                "back": [{"type": "term", "field": "Term"}],
            }
            (group / "first.json").write_text(json.dumps(template), encoding="utf-8")
            (group / "second.json").write_text(json.dumps(template), encoding="utf-8")
            output = root / ".generated"

            with patch("sys.stderr", new_callable=io.StringIO) as stderr:
                from anki_template_generator.cli import generate_all_configs
                succeeded, failed = generate_all_configs(source, output)

            self.assertEqual(succeeded, [])
            self.assertEqual(len(failed), 2)
            self.assertIn("Output collision", stderr.getvalue())
            self.assertFalse((output / "words" / "Shared Name").exists())

    def test_generate_all_allows_output_directory_above_source_root(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "templates"
            nested = source / "words"
            nested.mkdir(parents=True)
            config = {
                "schema_version": 3,
                "name": "Words",
                "front": [{"type": "term", "field": "Term"}],
                "back": [{"type": "term", "field": "Term"}],
            }
            (nested / "template.json").write_text(json.dumps(config), encoding="utf-8")

            from anki_template_generator.cli import generate_all_configs
            succeeded, failed = generate_all_configs(source, root)

            self.assertEqual(len(succeeded), 1)
            self.assertEqual(failed, [])
            self.assertTrue((root / "words" / "Words" / "front.html").is_file())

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
            front_output = (output / "front.html").read_text(encoding="utf-8")
            back_output = (output / "back.html").read_text(encoding="utf-8")
            self.assertIn("<main>{{Lemma}}</main>\n", front_output)
            self.assertIn("<main>{{MeaningEN}}</main>\n", back_output)
            self.assertIn('id="atg-source-config"', front_output)
            self.assertNotIn('id="atg-source-config"', back_output)
            self.assertIn("ATG GENERATED FRONT TEMPLATE", front_output)
            self.assertIn("ATG CARD CONTENT", front_output)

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
            front_output = (output / "front.html").read_bytes()
            back_output = (output / "back.html").read_bytes()
            self.assertIn(front.encode("utf-8"), front_output)
            self.assertIn(back.encode("utf-8"), back_output)
            self.assertIn(b'id="atg-source-config"', front_output)
            self.assertNotIn(b'id="atg-source-config"', back_output)
            self.assertFalse((output / "javascript.js").exists())
            self.assertNotIn(b"<script", front_output)


    def test_component_front_embeds_verbatim_source_json_and_html_comments(self):
        config = json.loads(
            (ROOT / "tests/fixtures/component_mode/template.json").read_text(encoding="utf-8")
        )
        marker = 'Preserve </template> & <markup> exactly'
        config["javascript"] = "custom-{{Anki}}.js"
        config["header"]["items"].append({
            "type": "text",
            "text": marker,
            "position": "left",
        })
        source_text = json.dumps(config, ensure_ascii=False, indent=2) + "\n"

        class SourceParser(HTMLParser):
            def __init__(self):
                super().__init__(convert_charrefs=True)
                self.in_source = False
                self.source_parts = []

            def handle_starttag(self, tag, attrs):
                if tag == "template" and dict(attrs).get("id") == "atg-source-config":
                    self.in_source = True

            def handle_endtag(self, tag):
                if tag == "template" and self.in_source:
                    self.in_source = False

            def handle_data(self, data):
                if self.in_source:
                    self.source_parts.append(data)

        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory, "template.json")
            config_path.write_text(source_text, encoding="utf-8")
            Path(directory, config["javascript"]).write_text(
                "// embedded source filename contains Anki delimiters\n",
                encoding="utf-8",
            )
            output = generator.generate_component_template(
                config, Path(directory, "generated"), config_path
            )
            front = (output / "front.html").read_text(encoding="utf-8")
            back = (output / "back.html").read_text(encoding="utf-8")

        parser = SourceParser()
        parser.feed(front)
        self.assertEqual("".join(parser.source_parts), source_text)
        self.assertIn("ATG GENERATED FRONT TEMPLATE", front)
        self.assertIn("ATG SOURCE CONFIGURATION", front)
        self.assertIn("ATG COMPONENT: TERM", front)
        self.assertIn("ATG JAVASCRIPT RUNTIME", front)
        self.assertIn("data-generator-version=", front)
        self.assertIn("data-schema-version=", front)
        self.assertIn("data-source-sha256=", front)
        source_hash = hashlib.sha256(source_text.encode("utf-8")).hexdigest()
        self.assertIn('data-source-sha256="{}"'.format(source_hash), front)
        self.assertNotIn(marker, front, "HTML-like source values must be encoded")
        self.assertIn("&#123;&#123;Anki", front)
        self.assertNotIn("{{Anki}}", front, "embedded source must not trigger Anki substitutions")
        self.assertNotIn('id="atg-source-config"', back)
        self.assertIn("ATG GENERATED BACK TEMPLATE", back)
        self.assertIn("ATG COMPONENT: EXAMPLE_LIST", back)

    def test_custom_html_source_block_is_recoverable_without_mutating_authored_markup(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path, config = self._custom_html_files(
                directory,
                front="<article>\n  {{Lemma}}\n</article>\n",
                back="<section>{{MeaningEN}}</section>\n",
            )
            original_source = config_path.read_text(encoding="utf-8")
            output = generator.generate_custom_html(
                config, config_path, Path(directory, "generated")
            )
            front = (output / "front.html").read_text(encoding="utf-8")
            back = (output / "back.html").read_text(encoding="utf-8")

        class SourceParser(HTMLParser):
            def __init__(self):
                super().__init__(convert_charrefs=True)
                self.in_source = False
                self.source_parts = []

            def handle_starttag(self, tag, attrs):
                if tag == "template" and dict(attrs).get("id") == "atg-source-config":
                    self.in_source = True

            def handle_endtag(self, tag):
                if tag == "template" and self.in_source:
                    self.in_source = False

            def handle_data(self, data):
                if self.in_source:
                    self.source_parts.append(data)

        parser = SourceParser()
        parser.feed(front)
        self.assertEqual("".join(parser.source_parts), original_source)
        self.assertIn("<article>\n  {{Lemma}}\n</article>\n", front)
        self.assertIn("<section>{{MeaningEN}}</section>\n", back)
        self.assertNotIn('id="atg-source-config"', back)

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
            ), patch("sys.stderr", new=io.StringIO()) as stderr:
                with self.assertRaises(SystemExit) as raised:
                    generator.main()
            self.assertEqual(raised.exception.code, 1)
            self.assertIn("Error:", stderr.getvalue())
            self.assertIn("Expecting property name", stderr.getvalue())

    def test_cli_errors_return_nonzero_and_report_the_problem(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory, "invalid.json")
            config_path.write_text("{invalid", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(ROOT / "generator.py"), "generate", str(config_path)],
                cwd=directory,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("Error:", result.stderr)
            self.assertIn("Expecting property name", result.stderr)

    def test_installed_cli_reports_errors_without_traceback(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory, "invalid.json")
            config_path.write_text("{invalid", encoding="utf-8")
            code = (
                "import sys; "
                "sys.path.insert(0, {!r}); "
                "from anki_template_generator.cli import main; "
                "main()"
            ).format(str(ROOT / "src"))
            result = subprocess.run(
                [
                    sys.executable,
                    "-c",
                    code,
                    "generate",
                    str(config_path),
                ],
                cwd=directory,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("Error:", result.stderr)
            self.assertIn("Expecting property name", result.stderr)
            self.assertNotIn("Traceback", result.stderr)

    def test_regeneration_removes_stale_javascript_file(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path, config = self._custom_html_files(
                directory, javascript="window.firstGeneration = true;"
            )
            output_root = Path(directory, "generated")
            first_output = generator.generate_custom_html(
                config, config_path, output_root
            )
            javascript_path = first_output / "javascript.js"
            self.assertTrue(javascript_path.is_file())

            config.pop("javascript")
            second_output = generator.generate_custom_html(
                config, config_path, output_root
            )
            self.assertEqual(first_output, second_output)
            self.assertFalse(javascript_path.exists())

    def test_output_baseline_matches_sha256_manifest_and_repeats(self):
        manifest = json.loads(
            (BASELINE_DIR / "sha256.json").read_text(encoding="utf-8")
        )
        custom_dir = BASELINE_DIR / "custom_html"
        configs = {
            "component_example": ROOT / "tests/fixtures/component_mode/template.json",
            "component_term_only": BASELINE_DIR / "component_term_only.json",
            "custom_html_repeatable": custom_dir / "template.json",
            "custom_html_repeatable_no_source_js": custom_dir / "template_plain.json",
        }
        self.assertEqual(set(configs), set(manifest))

        with tempfile.TemporaryDirectory() as directory:
            for scenario, config_path in configs.items():
                expected_hashes = manifest[scenario]
                expected_files = set(expected_hashes)
                previous_hashes = None
                for run in (1, 2):
                    with self.subTest(scenario=scenario, run=run):
                        output_root = Path(directory, scenario + "-" + str(run))
                        result = subprocess.run(
                            [
                                sys.executable,
                                str(ROOT / "generator.py"),
                                "generate",
                                str(config_path),
                                "--output",
                                str(output_root),
                            ],
                            cwd=directory,
                            capture_output=True,
                            text=True,
                        )
                        self.assertEqual(result.returncode, 0, result.stderr)
                        output_name = json.loads(
                            config_path.read_text(encoding="utf-8")
                        )["name"]
                        output_dir = output_root / output_name
                        actual_files = {
                            path.name for path in output_dir.iterdir() if path.is_file()
                        }
                        self.assertEqual(actual_files, expected_files)
                        actual_hashes = {
                            name: hashlib.sha256((output_dir / name).read_bytes()).hexdigest()
                            for name in sorted(actual_files)
                        }
                        for name, expected_digest in expected_hashes.items():
                            self.assertEqual(
                                actual_hashes[name],
                                expected_digest,
                                "baseline mismatch: {}/{}".format(scenario, name),
                            )
                        if previous_hashes is not None:
                            self.assertEqual(actual_hashes, previous_hashes)
                        previous_hashes = actual_hashes

    def test_runtime_order_and_standalone_javascript_match_inline_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            component_output = generator.generate_component_template(
                json.loads(
                    (ROOT / "tests/fixtures/component_mode/template.json").read_text(
                        encoding="utf-8"
                    )
                ),
                Path(directory, "component"),
                ROOT / "tests/fixtures/component_mode/template.json",
            )
            component_js = (component_output / "javascript.js").read_text(
                encoding="utf-8"
            )
            component_order = [
                "window.AnkiTemplate.bindOnce = function",
                "var handlersByElement = api._interactionHandlersByElement",
                "function splitFieldValue",
                "window.customActions.replayWord = function",
                "window.AnkiTemplate.configureInteractions(",
            ]
            positions = [component_js.index(marker) for marker in component_order]
            self.assertEqual(positions, sorted(positions))
            for side in ("front.html", "back.html"):
                markup = (component_output / side).read_text(encoding="utf-8")
                scripts = re.findall(r"<script>(.*?)</script>", markup, re.DOTALL)
                self.assertEqual(len(scripts), 1)
                if side == "back.html":
                    self.assertIn("function splitFieldValue", scripts[0])
                    self.assertNotIn("function renderHints", scripts[0])
                else:
                    self.assertIn("function renderHints", scripts[0])
                    self.assertNotIn("function splitFieldValue", scripts[0])
                self.assertIn(
                    "window.AnkiTemplate.configureInteractions(", scripts[0]
                )

            custom_source = "window.baselineCustom = true;"
            config_path, config = self._custom_html_files(
                directory,
                javascript=custom_source,
                back=(
                    '<main><div data-anki-list data-separator="|" '
                    '>{{MeaningEN}}</div></main>'
                ),
            )
            custom_output = generator.generate_custom_html(
                config, config_path, Path(directory, "custom")
            )
            custom_js = (custom_output / "javascript.js").read_text(
                encoding="utf-8"
            )
            self.assertEqual(custom_js, custom_source)
            for side in ("front.html", "back.html"):
                markup = (custom_output / side).read_text(encoding="utf-8")
                scripts = re.findall(r"<script>(.*?)</script>", markup, re.DOTALL)
                self.assertEqual(len(scripts), 1)
                self.assertIn("window.AnkiTemplate.bindOnce = function", scripts[0])
                self.assertIn(custom_js, scripts[0])
                if side == "back.html":
                    self.assertIn("function splitFieldValue", scripts[0])
                    self.assertLess(
                        scripts[0].index("window.AnkiTemplate.bindOnce = function"),
                        scripts[0].index("function splitFieldValue"),
                    )
                    self.assertLess(
                        scripts[0].index("function splitFieldValue"),
                        scripts[0].index(custom_js),
                    )
                else:
                    self.assertNotIn("function splitFieldValue", scripts[0])
                    self.assertLess(
                        scripts[0].index("window.AnkiTemplate.bindOnce = function"),
                        scripts[0].index(custom_js),
                    )

    def test_repeatable_renderer_custom_html_bundle_smoke(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path, config = self._custom_html_files(
                directory,
                back=(
                    '<main><div class="anki-field-list" data-anki-list '
                    'data-display-mode="step" data-separator="|">'
                    '{{MeaningEN}}</div></main>'
                ),
            )
            output = generator.generate_custom_html(
                config, config_path, Path(directory, "generated")
            )
            back = (output / "back.html").read_text(encoding="utf-8")
            self.assertIn("data-display-mode=\"step\"", back)
            self.assertIn("splitFieldValue", back)
            self.assertNotIn(
                'data-preserve-html-wrappers="true"', back.split("<script>", 1)[0]
            )
            self.assertEqual(back.count("<script>"), 1)
            self.assertIn("MeaningEN", (output / "INSTALL.txt").read_text(encoding="utf-8"))


    def test_component_mode_cli_generates_complete_bundle_from_references(self):
        example_dir = ROOT / "tests" / "fixtures" / "component_mode"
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
            self.assertNotIn("Collection — Editorial structured-data composition.", css)
            javascript = (output / "javascript.js").read_text(encoding="utf-8")
            scope_selector = _card_scope_selector(self, front)
            self.assertEqual(scope_selector, _card_scope_selector(self, back))
            self.assertIn("{{#Term}}", front)
            self.assertNotIn("{{FrontSide}}", back)
            self.assertEqual(front.count("anki-component-header\""), 1)
            self.assertEqual(back.count("anki-component-header\""), 1)
            self.assertIn('aria-label="Card metadata"', front)
            self.assertIn('{{#POS}}<span class="anki-component-header__item', front)
            self.assertIn('{{#CEFR}}<span class="anki-component-header__item', back)
            self.assertIn(
                '{{#Term}}<header class="anki-component anki-component--term" '
                'data-atg-field="Term" data-atg-component-type="term" '
                'data-atg-show-label="false" data-atg-font-size="medium">',
                back,
            )
            self.assertEqual(back.count("{{Term}}"), 1)
            self.assertLess(back.index("{{#Term}}"), back.index("{{#Definitions}}"))
            self.assertIn('data-display-mode="expand" data-overflow="expand"', back)
            self.assertIn('data-initial-visible="1"', back)
            self.assertIn('data-display-mode="step"', back)
            self.assertIn(
                'data-item-style="callout"', back
            )
            self.assertNotIn('data-preserve-html-wrappers="true"', back)
            self.assertIn(
                'class="anki-component__heading"><div class="anki-component__heading-copy">'
                '<p class="anki-component__eyebrow">EXAMPLE</p>'
                '<h2 class="anki-component__title">Examples</h2></div>'
                '<div class="anki-field-list__controls" data-atg-list-controls></div></div>',
                back,
            )
            self.assertIn(
                '<p class="anki-component__eyebrow">HINT</p>'
                '<h2 class="anki-component__title">Mnemonics</h2>',
                back,
            )
            self.assertNotIn("<hr id=answer>", back)
            self.assertIn('data-anki-action-scope="examples"', back)
            for field_name in ("Definitions", "Examples", "Mnemonics"):
                self.assertIn("{{" + field_name + "}}", back)
            self.assertIn('data-display-mode="expand"', back)
            self.assertIn('data-initial-visible="1"', back)
            self.assertNotIn("data-item-mode", back)
            self.assertIn("anki-component--term", css)
            self.assertIn("anki-component-header", css)
            self.assertIn(scope_selector + " .anki-component--term-compact h1", css)
            self.assertIn(".nightMode " + scope_selector + ",\n.night_mode " + scope_selector + " {", css)
            self.assertIn("--atg-color-text: #e7ecec;", css)
            self.assertIn("@media (max-width: 480px)", css)
            self.assertNotIn("min-height: 68vh", css)
            self.assertNotIn("min-height: 72vh", css)
            self.assertIn("anki-field-list__item--definition", css)
            self.assertIn("anki-field-list__item--example", css)
            self.assertIn("anki-field-list__item--mnemonic", css)
            self.assertIn(
                scope_selector + " .anki-field-list__item--mnemonic,\n" + scope_selector + " .anki-field-list__item--callout",
                css,
            )
            self.assertNotIn("min-height: 28px", css)
            self.assertIn("min-width: var(--atg-control-min-height)", css)
            self.assertIn("min-height: var(--atg-control-min-height)", css)
            self.assertIn(
                scope_selector + ' .anki-component[data-atg-show-label="false"] '
                '.anki-component__heading:not([data-atg-list-navigation])',
                css,
            )
            self.assertIn('data-atg-list-navigation', javascript)
            self.assertIn(scope_selector + " .anki-field-list__controls {", css)
            heading_css = css.split(scope_selector + " .anki-component__heading {", 1)[1].split("}", 1)[0]
            self.assertIn("display: flex;", heading_css)
            controls_css = css.split(
                scope_selector + " .anki-field-list__controls {", 1
            )[1].split("}", 1)[0]
            self.assertIn("border-radius: var(--atg-radius-pill);", controls_css)
            self.assertIn("background: var(--atg-color-surface-soft);", controls_css)
            navigation_css = css.split(
                scope_selector + " .anki-field-list__step-navigation {", 1
            )[1].split("}", 1)[0]
            self.assertNotIn("position: absolute", navigation_css)
            self.assertIn("controls.appendChild(navigation)", javascript)
            self.assertIn("getListControlHost", javascript)
            self.assertIn(".anki-component__heading", javascript)
            self.assertIn("display: flex;", css.split(
                scope_selector + " .anki-component__heading-copy {", 1
            )[1].split("}", 1)[0])
            self.assertIn(scope_selector + " .anki-component--definition-list,\n" + scope_selector + " .anki-component--example-list", css)
            back_surface = (
                scope_selector + ".anki-component-card--back .anki-component--definition-list,\n"
                + scope_selector + ".anki-component-card--back .anki-component--example-list,\n"
                + scope_selector + ".anki-component-card--back .anki-component--mnemonic {\n"
                "  padding: clamp(0.75rem, 2.5vw, 1.1rem);\n"
                "  border: 1px solid var(--atg-color-border);\n"
                "  border-radius: var(--atg-radius-card);\n"
                "  background: var(--atg-color-surface);"
            )
            self.assertIn(back_surface, css)
            self.assertIn("--atg-color-surface: #263237;", css)
            self.assertIn("background: var(--atg-color-surface);", css)
            self.assertNotIn(
                scope_selector + ".anki-component-card--front .anki-component--definition-list", css
            )
            for class_name, close_tag in (
                ("anki-component--definition-list", "</section>"),
                ("anki-component--example-list", "</section>"),
                ("anki-component--mnemonic", "</aside>"),
            ):
                component_markup = back.split(
                    'class="anki-component ' + class_name + '"', 1
                )[1].split(close_tag, 1)[0]
                self.assertIn('class="anki-component__heading"', component_markup)
                self.assertIn(
                    'class="anki-field-list anki-component__list"', component_markup
                )
            self.assertIn("window.AnkiTemplate.bindOnce", javascript)
            self.assertIn("configureInteractions", javascript)
            self.assertIn("customActions.replayWord", javascript)
            self.assertIn('"1":"audio.replay"', back)
            self.assertIn("ArrowRight", back)
            self.assertIn("Term", (output / "INSTALL.txt").read_text(encoding="utf-8"))
            self.assertIn("Definitions", (output / "INSTALL.txt").read_text(encoding="utf-8"))
            self.assertIn("POS", (output / "INSTALL.txt").read_text(encoding="utf-8"))
            self.assertIn("CEFR", (output / "INSTALL.txt").read_text(encoding="utf-8"))

    def test_component_schema_version_is_required_and_only_v3_is_supported(self):
        valid = {
            "schema_version": 3,
            "name": "Schema Three",
            "front": [{"type": "term", "field": "Term"}],
            "back": [],
        }
        self.assertEqual(generator.validate_component_config(valid)[0], ["Term"])

        for invalid_version in (None, 0, 1, 2, True, "2"):
            with self.subTest(schema_version=invalid_version):
                invalid = dict(valid)
                if invalid_version is None:
                    invalid.pop("schema_version")
                else:
                    invalid["schema_version"] = invalid_version
                with self.assertRaisesRegex(ValueError, "schema_version"):
                    generator.validate_component_config(invalid)

        with self.assertRaisesRegex(ValueError, "Unsupported component config key.*back_context"):
            generator.validate_component_config(
                dict(valid, back_context={"mode": "none"})
            )

    def test_component_front_and_back_are_independent_and_header_visibility_is_explicit(self):
        config = {
            "schema_version": 3,
            "name": "Independent Sides",
            "field_content": {
                "BackFirst": {
                    "format": "delimited",
                    "shape": "list",
                    "separator": "|",
                }
            },
            "header": {
                "enabled": True,
                "show_on": ["front", "back"],
                "items": [{"type": "text", "text": "MARK", "position": "left"}],
            },
            "front": [
                {"type": "term", "field": "Term"},
                {"type": "rich_content", "field": "FrontOnly"},
            ],
            "back": [
                {"type": "definition_list", "field": "BackFirst"},
                {"type": "rich_content", "field": "BackSecond"},
            ],
        }
        with tempfile.TemporaryDirectory() as directory:
            output = generator.generate_component_template(config, directory)
            front = (output / "front.html").read_text(encoding="utf-8")
            back = (output / "back.html").read_text(encoding="utf-8")
            front_markup = front.split("ATG CARD CONTENT", 1)[1].split("</main>", 1)[0]
            back_markup = back.split("ATG CARD CONTENT", 1)[1].split("</main>", 1)[0]
            self.assertIn("{{#Term}}", front_markup)
            self.assertIn("{{#FrontOnly}}", front_markup)
            self.assertNotIn("BackFirst", front_markup)
            self.assertNotIn("BackSecond", front_markup)
            self.assertNotIn("{{FrontSide}}", back_markup)
            self.assertNotIn("{{Term}}", back_markup)
            self.assertNotIn("FrontOnly", back_markup)
            self.assertLess(back_markup.index("{{#BackFirst}}"), back_markup.index("{{#BackSecond}}"))
            self.assertEqual(front_markup.count("MARK"), 1)
            self.assertEqual(back_markup.count("MARK"), 1)

            back_only_header = dict(
                config,
                name="Back Header Only",
                header=dict(config["header"], show_on=["back"]),
            )
            back_only_output = generator.generate_component_template(
                back_only_header, Path(directory, "back-header")
            )
            front_only = (back_only_output / "front.html").read_text(encoding="utf-8")
            back_only = (back_only_output / "back.html").read_text(encoding="utf-8")
            front_only_markup = front_only.split("ATG CARD CONTENT", 1)[1].split("</main>", 1)[0]
            back_only_markup = back_only.split("ATG CARD CONTENT", 1)[1].split("</main>", 1)[0]
            self.assertNotIn("MARK", front_only_markup)
            self.assertIn("MARK", back_only_markup)

    def test_component_css_scopes_are_unique_and_shared_by_front_back(self):
        base = {
            "schema_version": 3,
            "name": "Shared Note Type",
            "field_content": {
                "Hints": {"format": "delimited", "shape": "list", "separator": "|"}
            },
            "front": [
                {"type": "term", "field": "Term"},
                {"type": "hint", "field": "Hints"},
            ],
            "back": [{"type": "term", "field": "Term"}],
        }
        second = {
            "schema_version": 3,
            "name": "Shared Note Type",
            "front": [{"type": "term", "field": "Prompt"}],
            "back": [{"type": "term", "field": "Prompt"}],
        }
        with tempfile.TemporaryDirectory() as directory:
            first_output = generator.generate_component_template(
                base, Path(directory, "first")
            )
            second_output = generator.generate_component_template(
                second, Path(directory, "second")
            )
            first_front = (first_output / "front.html").read_text(encoding="utf-8")
            first_back = (first_output / "back.html").read_text(encoding="utf-8")
            second_front = (second_output / "front.html").read_text(encoding="utf-8")
            first_scope = _card_scope_selector(self, first_front)
            second_scope = _card_scope_selector(self, second_front)
            self.assertEqual(first_scope, _card_scope_selector(self, first_back))
            self.assertEqual(
                second_scope,
                _card_scope_selector(self, 
                    (second_output / "back.html").read_text(encoding="utf-8")
                ),
            )
            self.assertNotEqual(first_scope, second_scope)

            first_css = (first_output / "styling.css").read_text(encoding="utf-8")
            second_css = (second_output / "styling.css").read_text(encoding="utf-8")
            self.assertIn(first_scope, first_css)
            self.assertIn(second_scope, second_css)
            self.assertNotIn(second_scope, first_css)
            self.assertNotIn(first_scope, second_css)
            self.assertIn(first_scope + " .anki-hint__button", first_css)
            self.assertIn(".nightMode " + first_scope + ",\n.night_mode " + first_scope + " {", first_css)
            self.assertNotIn("__ATG_CARD_SCOPE__", first_css)
            for stylesheet, scope_selector in (
                (first_css, first_scope), (second_css, second_scope)
            ):
                css_without_comments = re.sub(
                    r"/\*.*?\*/", "", stylesheet, flags=re.DOTALL
                )
                for prelude in re.findall(r"([^{}]+)\{", css_without_comments):
                    prelude = prelude.strip()
                    if not prelude or prelude.startswith("@"):
                        continue
                    for selector in prelude.split(","):
                        self.assertIn(
                            scope_selector,
                            selector,
                            "every generated CSS selector must be scoped to its card root",
                        )

            install_text = (first_output / "INSTALL.txt").read_text(encoding="utf-8")
            self.assertIn(
                "append its styling.css to the existing shared Styling field",
                install_text,
            )

    def test_concept_a_overlay_targets_its_generated_template_scope(self):
        config_path = ROOT / "docs" / "design" / "archive" / "design_lab" / "editorial_card" / "template.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))

        with tempfile.TemporaryDirectory() as directory:
            output = generator.generate_component_template(config, directory)
            front = (output / "front.html").read_text(encoding="utf-8")
            back = (output / "back.html").read_text(encoding="utf-8")

        scope_selector = _card_scope_selector(self, back)
        self.assertEqual(scope_selector, _card_scope_selector(self, front))

        overlay_path = (
            ROOT
            / "docs"
            / "design"
            / "archive"
            / "design_lab"
            / "editorial_card"
            / "vocabulary-starter.css"
        )
        overlay = overlay_path.read_text(encoding="utf-8")
        self.assertIn(
            scope_selector,
            overlay,
            "Concept A overlay must target the scope generated from its current template.json",
        )

    def test_editorial_design_tokens_are_scoped_and_shared_across_components(self):
        theme = ROOT / "src/anki_template_generator/assets/themes/editorial"
        base_css = (theme / "base.css").read_text(encoding="utf-8")
        night_css = (theme / "night-mode.css").read_text(encoding="utf-8")

        self.assertIn("--atg-color-text: #202b33;", base_css)
        self.assertIn("--atg-font-size-body-large: 1.1rem;", base_css)
        self.assertIn("--atg-radius-card:", base_css)
        self.assertIn("--atg-control-min-height: 44px;", base_css)
        self.assertIn("--atg-font-size-eyebrow: 0.66rem;", base_css)
        self.assertIn("--atg-focus-ring-width: 2px;", base_css)
        palette = dict(re.findall(
            r"(--atg-color-[a-z-]+):\s*(#[0-9a-fA-F]{6});",
            base_css,
        ))

        def relative_luminance(color):
            channels = [int(color[index:index + 2], 16) / 255 for index in (1, 3, 5)]
            linear = [
                channel / 12.92 if channel <= 0.04045
                else ((channel + 0.055) / 1.055) ** 2.4
                for channel in channels
            ]
            return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

        def contrast_ratio(foreground, background):
            first = relative_luminance(foreground)
            second = relative_luminance(background)
            return (max(first, second) + 0.05) / (min(first, second) + 0.05)

        contrast_pairs = {
            "--atg-color-text-muted": (
                "--atg-color-canvas", "--atg-color-surface",
                "--atg-color-accent-soft", "--atg-color-surface-level",
            ),
            "--atg-color-text-subtle": ("--atg-color-canvas",),
            "--atg-color-text-muted-strong": (
                "--atg-color-canvas", "--atg-color-surface",
                "--atg-color-surface-level",
            ),
            "--atg-color-accent": (
                "--atg-color-canvas", "--atg-color-surface",
                "--atg-color-surface-level",
            ),
            "--atg-color-accent-muted": ("--atg-color-surface-level",),
            "--atg-color-control-muted": (
                "--atg-color-canvas", "--atg-color-surface",
                "--atg-color-surface-chip",
            ),
        }
        for foreground_token, background_tokens in contrast_pairs.items():
            for background_token in background_tokens:
                with self.subTest(foreground=foreground_token, background=background_token):
                    self.assertGreaterEqual(
                        contrast_ratio(palette[foreground_token], palette[background_token]),
                        4.5,
                        f"{foreground_token} on {background_token} must meet WCAG AA text contrast",
                    )

        self.assertIn(
            ".atg-activity__option.is-selected,\n"
            "__ATG_CARD_SCOPE__ .atg-sequence__row.is-selected {",
            base_css,
        )
        self.assertIn(
            "outline: var(--atg-focus-ring-width) solid var(--atg-color-focus);",
            base_css,
        )
        self.assertIn(
            ".nightMode __ATG_CARD_SCOPE__,\n.night_mode __ATG_CARD_SCOPE__ {",
            night_css,
        )
        self.assertIn("--atg-color-text: #e7ecec;", night_css)

        for filename in (
            "components.css", "components-metadata.css", "repeatable.css",
            "collection.css", "hint.css", "regex-input.css", "activity.css",
            "sequence.css", "rich-content.css",
        ):
            stylesheet = (theme / filename).read_text(encoding="utf-8")
            self.assertIn("var(--atg-color-", stylesheet, filename)

        metadata_css = (theme / "components-metadata.css").read_text(encoding="utf-8")
        sequence_css = (theme / "sequence.css").read_text(encoding="utf-8")
        repeatable_css = (theme / "repeatable.css").read_text(encoding="utf-8")
        activity_css = (theme / "activity.css").read_text(encoding="utf-8")
        responsive_css = (theme / "responsive.css").read_text(encoding="utf-8")
        self.assertIn("font-size: var(--atg-font-size-body-large);", sequence_css)
        components_css = (theme / "components.css").read_text(encoding="utf-8")
        hint_css = (theme / "hint.css").read_text(encoding="utf-8")
        regex_input_css = (theme / "regex-input.css").read_text(encoding="utf-8")
        rich_content_css = (theme / "rich-content.css").read_text(encoding="utf-8")
        self.assertEqual(components_css.count("margin: 0 0 var(--atg-space-4);"), 3)
        self.assertIn("margin: 0 0 var(--atg-space-4);", rich_content_css)
        self.assertIn("margin: var(--atg-space-4) 0;", hint_css)
        self.assertIn("margin: var(--atg-space-4) 0;", regex_input_css)
        for stylesheet in (components_css, hint_css, regex_input_css):
            self.assertNotIn("margin: 0.9rem", stylesheet)
        # Rich Content uses this local margin only for authored <figure> spacing.
        self.assertIn("margin: 0.9rem auto;", rich_content_css)
        self.assertIn("font-size: var(--atg-font-size-body);", activity_css)
        self.assertIn("font-size: var(--atg-font-size-meta);", metadata_css)
        self.assertIn("border-radius: var(--atg-radius-control);", activity_css)
        self.assertNotIn("border-radius: 0.7rem;", activity_css)
        self.assertIn("border-radius: var(--atg-radius-pill);", metadata_css)
        self.assertNotIn("border-radius: 999px;", metadata_css)
        self.assertIn("min-width: var(--atg-control-min-height);", repeatable_css)
        self.assertIn("min-height: var(--atg-control-min-height);", repeatable_css)
        self.assertNotIn("min-height: 28px;", repeatable_css)
        self.assertNotIn(".atg-sequence__handle:focus-visible", sequence_css)
        self.assertNotIn(".anki-field-list__step-button { min-width: 44px", responsive_css)

    def test_editorial_reduced_motion_disables_nonessential_transitions(self):
        theme = ROOT / "src/anki_template_generator/assets/themes/editorial"
        base_css = (theme / "base.css").read_text(encoding="utf-8")

        self.assertIn("@media (prefers-reduced-motion: reduce)", base_css)
        self.assertIn(
            '.anki-component[data-atg-active-section="true"]',
            base_css,
        )
        self.assertIn(".atg-sequence__row {", base_css)
        self.assertIn("transition: none;", base_css)

    def test_term_appearance_is_instance_scoped_and_validated(self):
        renderer = generator.COMPONENT_REGISTRY["term"].renderer
        default_markup = renderer({"field": "Term"})
        explicit_default_markup = renderer({"field": "Term", "appearance": "default"})
        compact_markup = renderer({"field": "Term", "appearance": "compact"})
        self.assertEqual(default_markup, explicit_default_markup)
        self.assertIn("anki-component--term-compact", compact_markup)
        self.assertNotIn("anki-component--term-compact", default_markup)

        config = {
            "schema_version": 3,
            "name": "Term Appearances",
            "front": [
                {"type": "term", "field": "Term"},
                {"type": "term", "field": "DefaultTerm", "appearance": "default"},
            ],
            "back": [
                {"type": "term", "field": "Term", "appearance": "compact"},
                {"type": "term", "field": "DefaultTerm"},
            ],
        }
        with tempfile.TemporaryDirectory() as directory:
            output = generator.generate_component_template(config, directory)
            front = (output / "front.html").read_text(encoding="utf-8")
            back = (output / "back.html").read_text(encoding="utf-8")
            self.assertNotIn("anki-component--term-compact", front)
            self.assertEqual(back.count("anki-component--term-compact"), 1)
            scope_selector = _card_scope_selector(self, back)
            self.assertIn(scope_selector + " .anki-component--term-compact h1", (output / "styling.css").read_text(encoding="utf-8"))

        invalid = dict(config)
        invalid["back"] = [{"type": "term", "field": "Term", "appearance": "large"}]
        with self.assertRaisesRegex(ValueError, r"back\[0\]\.appearance.*default.*compact"):
            generator.validate_component_config(invalid)

    def test_component_display_modes_and_initial_visible_normalization(self):
        base = {
            "schema_version": 3,
            "name": "Display Modes",
            "field_content": {
                "Definitions": {
                    "format": "delimited",
                    "shape": "list",
                    "separator": "|",
                }
            },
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
                _, _, back_components, _, _ = generator.validate_component_config(config)
                component = back_components[0]
                self.assertEqual(component["display_mode"], mode)
                self.assertEqual(component["initial_visible"], initial_visible)
                self.assertEqual(component["display_limit"], maximum)

    def test_repeatable_component_heading_uses_type_and_field_label(self):
        inferred = generator._repeatable_component_heading(
            {"field": "Memory_Hint"}, "HINT"
        )
        explicit = generator._repeatable_component_heading(
            {"field": "ExampleText", "label": "Study <trick>"}, "EXAMPLE"
        )
        self.assertIn('<div class="anki-component__heading-copy">', inferred)
        self.assertIn('<p class="anki-component__eyebrow">HINT</p>', inferred)
        self.assertIn('<h2 class="anki-component__title">Memory Hint</h2>', inferred)
        self.assertIn('<div class="anki-field-list__controls" data-atg-list-controls></div>', inferred)
        self.assertIn('<p class="anki-component__eyebrow">EXAMPLE</p>', explicit)
        self.assertIn(
            '<h2 class="anki-component__title">Study &lt;trick&gt;</h2>', explicit
        )

    def test_repeatable_component_front_keeps_legacy_heading(self):
        config = {
            "schema_version": 3,
            "name": "Front Repeatable",
            "field_content": {
                "Examples": {
                    "format": "delimited",
                    "shape": "list",
                    "separator": "|",
                },
                "Meaning": {
                    "format": "delimited",
                    "shape": "list",
                    "separator": "|",
                },
            },
            "front": [{"type": "example_list", "field": "Examples"}],
            "back": [{"type": "definition_list", "field": "Meaning"}],
        }
        with tempfile.TemporaryDirectory() as directory:
            output = generator.generate_component_template(config, Path(directory))
            front = (output / "front.html").read_text(encoding="utf-8")
            back = (output / "back.html").read_text(encoding="utf-8")
            self.assertIn(
                '<div class="anki-component__heading">'
                '<div class="anki-component__heading-copy">'
                '<p class="anki-component__eyebrow">IN CONTEXT</p>'
                '<h2 class="anki-component__title">Examples</h2></div>'
                '<div class="anki-field-list__controls" data-atg-list-controls></div></div>',
                front,
            )
            self.assertIn('class="anki-component__heading"', front)
            self.assertIn(
                '<p class="anki-component__eyebrow">DEFINITION</p>', back
            )

    def test_inline_javascript_includes_activity_and_sequence_runtime_without_other_flags(self):
        from anki_template_generator.rendering.scripts import _inline_javascript

        cases = (
            ("include_activity_runtime", "root.AnkiTemplateActivity"),
            ("include_sequence_runtime", "root.AnkiTemplateSequence"),
        )
        for flag, runtime_api in cases:
            with self.subTest(runtime=flag):
                result = _inline_javascript(
                    "<main>card</main>",
                    None,
                    **{flag: True},
                )
                self.assertIn("<script>", result)
                self.assertIn(runtime_api, result)
                self.assertIn("AnkiTemplateAttemptPersistence", result)
                self.assertIn("AnkiTemplateTableTokenizer", result)

    def test_component_mode_term_only_does_not_emit_javascript(self):
        config = {
            "schema_version": 3,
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
            "schema_version": 3,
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

    def test_component_registry_drives_validation_and_renderers(self):
        expected_types = {
            "term", "hint", "cloze", "regex_input", "answer_reveal",
            "categorize", "categorize_reveal", "sequence", "sequence_reveal",
            "definition_list", "example_list", "mnemonic", "collection", "rich_content"
        }
        expected_repeatable_types = {
            "definition_list", "example_list", "mnemonic", "collection"
        }
        expected_list_content_types = {"definition_list", "example_list", "mnemonic", "hint"}
        self.assertEqual(set(generator.COMPONENT_REGISTRY), expected_types)
        self.assertEqual(set(generator.COMPONENT_RENDERERS), expected_types)
        self.assertNotIn("rich_content", generator.COMPONENT_LIST_TYPES)
        for component_type, definition in generator.COMPONENT_REGISTRY.items():
            with self.subTest(component_type=component_type):
                self.assertEqual(definition.identifier, component_type)
                self.assertIs(
                    generator.COMPONENT_RENDERERS[component_type],
                    definition.renderer,
                )
                config = {
                    "schema_version": 3,
                    "name": "Registry Check",
                    "field_content": {
                        "Value": (
                        {
                            "format": "delimited",
                            "shape": "table",
                            "row_separator": "\n|",
                            "column_separator": "~",
                            "columns": [
                                {"name": "correct", "type": "boolean"},
                                {"name": "value", "type": "text"},
                            ],
                        }
                        if component_type == "collection"
                        else {
                            "format": "delimited",
                            "shape": "list",
                            "separator": "|",
                        }
                    )
                    } if component_type in expected_list_content_types | {"collection"} else {},
                    "front": [{"type": "term", "field": "Term"}],
                    "back": [{
                        "type": component_type,
                        **({"field": "Value"} if component_type != "answer_reveal" else {}),
                        **({"id": "registry_collection"} if component_type == "collection" else {}),
                    }],
                }
                if component_type == "answer_reveal":
                    config["field_content"] = {
                        "Questions": {
                            "format": "delimited",
                            "shape": "list",
                            "separator": "|",
                        }
                    }
                    config["front"] = [{
                        "type": "regex_input",
                        "id": "registry_qa",
                        "field": "Pattern",
                        "questions_field": "Questions",
                    }]
                    config["back"][0]["for"] = "registry_qa"
                    config["back"].insert(0, {"type": "term", "field": "Term"})
                elif component_type in ("categorize", "categorize_reveal"):
                    config["front"] = [{
                        "type": "categorize",
                        "id": "registry_activity",
                        "facts_field": "Facts",
                        "source": {},
                        "target": {},
                    }]
                    config["back"] = [{
                        "type": "categorize_reveal",
                        "for": "registry_activity",
                    }]
                elif component_type in ("sequence", "sequence_reveal"):
                    config["field_content"] = {
                        "Value": {
                            "format": "delimited",
                            "shape": "table",
                            "row_separator": "\n|",
                            "column_separator": "~",
                            "columns": [
                                {"name": "position", "type": "number"},
                                {"name": "value", "type": "text"},
                            ],
                        }
                    }
                    config["front"] = [{
                        "type": "sequence",
                        "id": "registry_sequence",
                        "field": "Value",
                        "position_column": "position",
                        "value_column": "value",
                    }]
                    config["back"] = [{
                        "type": "sequence_reveal",
                        "for": "registry_sequence",
                    }]
                _, _, back, _, _ = generator.validate_component_config(config)
                self.assertEqual(
                    definition.repeatable,
                    component_type in expected_repeatable_types,
                )
                self.assertEqual(
                    definition.requires_list_content,
                    component_type == "hint",
                )
                if definition.repeatable:
                    self.assertEqual(
                        back[0]["item_style"], definition.default_item_style
                    )
                    required_options = (
                        {"selection", "order", "display", "show_columns"}
                        if component_type == "collection"
                        else {"item_style", "display"}
                    )
                    self.assertTrue(
                        required_options.issubset(definition.allowed_options)
                    )
                    self.assertNotIn("item_mode", definition.allowed_options)
                    self.assertNotIn("separator", definition.allowed_options)
                else:
                    self.assertIsNone(definition.default_item_style)

        invalid = {
            "schema_version": 3,
            "name": "Registry Error Path",
            "field_content": {
                    "Examples": {
                        "format": "delimited",
                        "shape": "list",
                        "separator": "|",
                    }
                },
            "front": [{"type": "term", "field": "Term"}],
            "back": [{"type": "example_list", "field": "Examples", "unknown": True}],
        }
        with self.assertRaisesRegex(ValueError, r"back\[0\].*unknown"):
            generator.validate_component_config(invalid)

    def test_editorial_back_concepts_generate_with_matching_scoped_overlays(self):
        variants = ("editorial_dictionary", "study_sheet")
        overlay_path = (
            ROOT / "docs" / "design" / "archive" / "design_lab" / "back_concepts"
            / "back-concepts.css"
        )
        overlay = overlay_path.read_text(encoding="utf-8")
        configs = []

        for variant in variants:
            with self.subTest(variant=variant):
                config_path = (
                    ROOT / "docs" / "design" / "archive" / "design_lab" / "back_concepts"
                    / variant / "template.json"
                )
                config = json.loads(config_path.read_text(encoding="utf-8"))
                configs.append(config)

                with tempfile.TemporaryDirectory() as directory:
                    output = generator.generate_component_template(config, directory)
                    front = (output / "front.html").read_text(encoding="utf-8")
                    back = (output / "back.html").read_text(encoding="utf-8")
                    scope_match = re.search(r"atg-scope-[0-9a-f]{16}", back)
                    self.assertIsNotNone(scope_match)
                    scope_class = scope_match.group(0)
                    self.assertIn(scope_class, overlay)
                    self.assertIn('data-atg-active-section="true"', overlay)
                    self.assertIn(".anki-field-list__controls", overlay)
                    self.assertIn("min-height: 44px;", overlay)
                    self.assertIn('data-display-mode="step"', back)
                    self.assertIn('data-display-mode="expand"', back)
                    self.assertIn('data-atg-list-controls', back)
                    self.assertTrue((output / "javascript.js").is_file())
                    self.assertIn("anki-component-card--front", front)
                    self.assertIn("anki-component-card--back", back)

        first, second = configs
        self.assertEqual(first["front"], second["front"])
        self.assertEqual(first["back"], second["back"])
        self.assertEqual(first["interaction"], second["interaction"])
        self.assertEqual(first["field_content"], second["field_content"])
        self.assertNotEqual(first["name"], second["name"])

    def test_rich_content_renders_front_and_back_fields(self):
        definition = generator.COMPONENT_REGISTRY["rich_content"]
        self.assertEqual(definition.identifier, "rich_content")
        self.assertFalse(definition.repeatable)
        self.assertEqual(
            definition.allowed_options,
            frozenset({"label", "show_label", "show_field_name"}),
        )
        self.assertIsNone(definition.default_item_style)
        self.assertIs(generator.COMPONENT_RENDERERS["rich_content"], definition.renderer)

        config = {
            "schema_version": 3,
            "name": "Rich Content Check",
            "front": [
                {"type": "term", "field": "Term"},
                {
                    "type": "rich_content",
                    "field": "FrontExplanation",
                    "label": "Front & Reading",
                },
            ],
            "back": [{
                "type": "rich_content",
                "field": "BackExplanation",
                "label": "",
                "show_label": True,
                "show_field_name": True,
            }],
        }
        field_names, front, back, _, _ = generator.validate_component_config(config)
        self.assertEqual(field_names, ["Term", "FrontExplanation", "BackExplanation"])
        self.assertFalse(front[1].get("repeatable", False))
        self.assertFalse(back[0].get("repeatable", False))

        with tempfile.TemporaryDirectory() as directory:
            output = generator.generate_component_template(config, directory)
            front_html = (output / "front.html").read_text(encoding="utf-8")
            back_html = (output / "back.html").read_text(encoding="utf-8")
            for markup, field_name in (
                (front_html, "FrontExplanation"),
                (back_html, "BackExplanation"),
            ):
                self.assertIn("{{#" + field_name + "}}", markup)
                self.assertIn("<div class=\"anki-rich-content\">{{" + field_name + "}}</div>", markup)
                self.assertIn("{{/" + field_name + "}}", markup)
                self.assertNotIn("data-anki-list", markup)
                self.assertNotIn("<script>", markup)
            self.assertIn("<h2 class=\"anki-component__title\">Front &amp; Reading</h2>", front_html)
            self.assertNotIn("<h2 class=\"anki-component__title\">Back Explanation</h2>", back_html)
            self.assertNotIn("<h2 class=\"anki-component__title\"></h2>", back_html)
            self.assertIn(
                '<span class="anki-component__field-name anki-component__field-name--standalone">BackExplanation</span>',
                back_html,
            )
            self.assertFalse((output / "javascript.js").exists())
            stylesheet = (output / "styling.css").read_text(encoding="utf-8")
            scope_selector = _card_scope_selector(self, front_html)
            self.assertIn(scope_selector + " .anki-rich-content img", stylesheet)
            self.assertIn("max-width: 100%;", stylesheet)
            self.assertIn("height: auto;", stylesheet)
            self.assertNotIn("\nimg {", stylesheet)
            self.assertIn(".nightMode " + scope_selector + ",\n.night_mode " + scope_selector + " {", stylesheet)

    def test_information_section_labels_are_primary_and_field_names_are_opt_in(self):
        config = {
            "schema_version": 3,
            "name": "Section Heading Semantics",
            "field_content": {
                field: {
                    "format": "delimited",
                    "shape": "list",
                    "separator": "|",
                }
                for field in ("Definitions", "Examples", "Mnemonics")
            },
            "front": [{"type": "term", "field": "Term"}],
            "back": [
                {
                    "type": "definition_list",
                    "field": "Definitions",
                    "label": "Meaning",
                    "show_label": True,
                    "show_field_name": True,
                },
                {
                    "type": "example_list",
                    "field": "Examples",
                    "label": "",
                    "show_label": True,
                },
                {
                    "type": "mnemonic",
                    "field": "Mnemonics",
                    "label": "",
                    "show_label": True,
                    "show_field_name": False,
                },
            ],
        }
        _, _, normalized_back, _, _ = generator.validate_component_config(config)
        self.assertTrue(normalized_back[0]["show_field_name"])

        with tempfile.TemporaryDirectory() as directory:
            output = generator.generate_component_template(config, directory)
            back_html = (output / "back.html").read_text(encoding="utf-8")

        self.assertIn('<h2 class="anki-component__title">Meaning</h2>', back_html)
        self.assertIn(
            '<span class="anki-component__field-name">Definitions</span>',
            back_html,
        )
        self.assertNotIn('<h2 class="anki-component__title">Examples</h2>', back_html)
        self.assertNotIn('<h2 class="anki-component__title">Mnemonics</h2>', back_html)
        self.assertNotIn('<h2 class="anki-component__title"></h2>', back_html)
        self.assertNotIn(
            '<span class="anki-component__field-name">Examples</span>',
            back_html,
        )

        invalid = dict(config)
        invalid["back"] = [dict(config["back"][0], show_field_name="yes")]
        with self.assertRaisesRegex(ValueError, r"back\[0\]\.show_field_name"):
            generator.validate_component_config(invalid)

    def test_rich_content_rejects_repeatable_options_with_parameter_path(self):
        repeatable_options = (
            "separator",
            "item_mode",
            "item_style",
            "display",
            "initial_visible",
            "limit",
            "overflow",
            "id",
        )
        for option in repeatable_options:
            with self.subTest(option=option):
                component = {"type": "rich_content", "field": "Explanation"}
                component[option] = {"mode": "step"} if option == "display" else 1
                config = {
                    "schema_version": 3,
                    "name": "Invalid Rich Content",
                    "front": [{"type": "term", "field": "Term"}],
                    "back": [component],
                }
                with self.assertRaisesRegex(ValueError, r"back\[0\].*" + option):
                    generator.validate_component_config(config)

        invalid_label = {
            "schema_version": 3,
            "name": "Invalid Rich Content Label",
            "front": [{"type": "term", "field": "Term"}],
            "back": [
                {"type": "rich_content", "field": "Explanation", "label": 7}
            ],
        }
        with self.assertRaisesRegex(ValueError, r"back\[0\]\.label"):
            generator.validate_component_config(invalid_label)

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
        with tempfile.TemporaryDirectory() as directory:
            config_path, config = self._custom_html_files(
                directory,
                back=(
                    '<main><div class="anki-field-list" data-anki-list '
                    'data-display-mode="step" data-separator="|">'
                    '{{MeaningEN}}</div></main>'
                ),
            )
            output = generator.generate_custom_html(
                config, config_path, Path(directory, "generated")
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
    this.className = (attributes && attributes.class) || "";
    this._text = text || "";
    this._html = html === undefined ? this._text : html;
  }
  getAttribute(name) {
    return Object.prototype.hasOwnProperty.call(this.attributes, name)
      ? this.attributes[name] : null;
  }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  hasAttribute(name) { return Object.prototype.hasOwnProperty.call(this.attributes, name); }
  matches(selector) {
    if (selector[0] === ".") {
      return this.className.split(/\s+/).includes(selector.slice(1));
    }
    if (selector[0] === "[") {
      return this.hasAttribute(selector.slice(1, -1));
    }
    return this.tagName === selector.toLowerCase();
  }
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
  appendChild(child) {
    if (child.parentNode) child.parentNode.removeChild(child);
    child.parentNode = this;
    this.children.push(child);
    return child;
  }
  removeChild(child) {
    this.children.splice(this.children.indexOf(child), 1);
    child.parentNode = null;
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
  "data-item-style": "example"
}, '<div class="anki-note-field"><p><strong>first</strong>||<em>second</em></p></div>', true);
const defaultExpand = makeList({
  "data-display-mode": "expand", "data-initial-visible": "1",
  "data-display-limit": "2", "data-item-style": "definition"
}, "one|two|three");
const limited = makeList({
  "data-display-mode": "limit", "data-display-limit": "2",
  "data-item-style": "example"
}, "one|two|three");
const stepA = makeList({
  "data-display-mode": "step", "data-item-label": "Example",
  "data-item-style": "callout"
}, '<aside class="anki-component anki-component--mnemonic"><strong>first</strong>|<strong>second</strong>|<strong>third</strong>|<strong>fourth</strong></aside>', true);
const stepB = makeList({
  "data-display-mode": "step", "data-item-label": "Example"
}, "alpha|beta");
const emptyStep = makeList({
  "data-display-mode": "step", "data-item-label": "Example"
}, "");
const titleRowA = new FakeElement("div");
titleRowA.className = "anki-component__heading";
const titleRowB = new FakeElement("div");
titleRowB.className = "anki-component__heading";
const componentA = new FakeElement("section", {"data-atg-show-label": "false"});
const componentB = new FakeElement("section", {"data-atg-show-label": "false"});
componentA.className = "anki-component";
componentB.className = "anki-component";
componentA.appendChild(titleRowA);
componentB.appendChild(titleRowB);
stepA.parentNode = componentA;
stepB.parentNode = componentB;
const lists = [all, hidden, expanded, htmlItems, defaultExpand, limited, stepA, stepB, emptyStep];
const visualTerm = new FakeElement("header", {
  "data-atg-field": "Term",
  "data-atg-component-type": "term",
  "data-atg-show-label": "false",
  "data-atg-font-size": "large"
});
const visualExamples = new FakeElement("section", {
  "data-atg-field": "Examples",
  "data-atg-component-type": "example_list",
  "data-atg-show-label": "false"
});
const visualConfig = new FakeElement("textarea", {"data-atg-local-config": ""});
visualConfig.value = JSON.stringify({
  fields: {
    Term: {font_size: "small", show_label: true},
    Examples: {show_label: true}
  }
});
global.window = globalThis;
global.document = {
  currentScript: new FakeElement("script"),
  querySelector: (selector) => selector === "[data-atg-local-config]" ? visualConfig : null,
  querySelectorAll: (selector) => {
    if (selector === "[data-anki-list]") return lists;
    if (selector === "[data-atg-field]") return [visualTerm, visualExamples];
    return [];
  },
  createElement: (tagName) => new FakeElement(tagName)
};
vm.runInThisContext(__RUNTIME__);
assert.equal(visualTerm.getAttribute("data-atg-font-size"), "small");
assert.equal(visualTerm.getAttribute("data-atg-show-label"), "true");
assert.equal(visualExamples.getAttribute("data-atg-show-label"), "true");
function renderedItems(container) { return container.children[0].children; }
assert.deepEqual(renderedItems(all).map((item) => item.textContent), ["first", "second||part"]);
assert.equal(all.children.length, 1, "all mode has no step navigation");
assert.equal(renderedItems(all)[0].className, "anki-field-list__item anki-field-list__item--definition");
assert.deepEqual(renderedItems(hidden).map((item) => item.textContent), ["one", "two"]);
assert.equal(hidden.children.length, 1, "hide/limit mode has no step navigation");
assert.equal(renderedItems(hidden)[0].className, "anki-field-list__item anki-field-list__item--example");
assert.equal(renderedItems(expanded).length, 3);
assert.equal(renderedItems(expanded)[0].className, "anki-field-list__item anki-field-list__item--mnemonic");
assert.equal(renderedItems(expanded)[1].hidden, true);
assert.deepEqual(renderedItems(defaultExpand).map((item) => item.textContent), ["one", "two"]);
assert.equal(renderedItems(defaultExpand)[0].hidden, false);
assert.equal(renderedItems(defaultExpand)[1].hidden, true);
assert.equal(defaultExpand.children[1].textContent, "Show 1 more");
assert.equal(defaultExpand.children.length, 2, "expand control stays after list content");
assert.deepEqual(renderedItems(limited).map((item) => item.textContent), ["one", "two"]);
assert.equal(limited.children.length, 1);
assert.deepEqual(renderedItems(stepA).map((item) => item.hidden), [false, true, true, true]);
assert.deepEqual(
  renderedItems(stepA).map((item) => item.className),
  Array(4).fill("anki-field-list__item anki-field-list__item--callout")
);
assert.deepEqual(
  renderedItems(stepA).map((item) => item.innerHTML),
  ["first", "second", "third", "fourth"].map((text) =>
    '<aside class="anki-component anki-component--mnemonic"><strong>' +
      text + "</strong></aside>"
  )
);
const controlsA = titleRowA.children[0];
const navA = controlsA.children[0];
assert.equal(
  titleRowA.getAttribute("data-atg-list-navigation"),
  "",
  "step navigation marks its heading so a label-hidden component can keep the controls visible"
);
assert.equal(navA.className, "anki-field-list__step-navigation");
const previousA = navA.querySelector("[data-anki-list-step-previous]");
const nextA = navA.querySelector("[data-anki-list-step-next]");
const positionA = navA.querySelector("[data-anki-list-step-position]");
const controlsB = titleRowB.children[0];
const navB = controlsB.children[0];
assert.equal(navB.className, "anki-field-list__step-navigation");
assert.equal(stepA.children.length, 1);
assert.equal(positionA.textContent, "1 / 4");
assert.equal(previousA.disabled, true);
assert.equal(nextA.disabled, false);
assert.equal(previousA.getAttribute("aria-label"), "Previous example");
assert.equal(nextA.getAttribute("aria-label"), "Next example");
nextA.click();
assert.equal(positionA.textContent, "2 / 4");
assert.deepEqual(renderedItems(stepA).map((item) => item.hidden), [true, false, true, true]);
assert.deepEqual(
  renderedItems(stepA).map((item) => item.className),
  Array(4).fill("anki-field-list__item anki-field-list__item--callout")
);
assert.deepEqual(
  renderedItems(stepA).map((item) => item.innerHTML),
  ["first", "second", "third", "fourth"].map((text) =>
    '<aside class="anki-component anki-component--mnemonic"><strong>' +
      text + "</strong></aside>"
  )
);
assert.equal(navB.querySelector("[data-anki-list-step-position]").textContent, "1 / 2");
assert.equal(renderedItems(emptyStep).length, 0);
assert.equal(emptyStep.querySelector("[data-anki-list-step-position]").textContent, "0 / 0");
assert.equal(emptyStep.querySelector("[data-anki-list-step-previous]").disabled, true);
assert.equal(emptyStep.querySelector("[data-anki-list-step-next]").disabled, true);
assert.equal(
  renderedItems(stepB)[0].className,
  "anki-field-list__item anki-field-list__item--default",
  "default items remain unstyled callouts unless configured"
);
assert.equal(navA.keyDown("ArrowRight"), true);
assert.equal(positionA.textContent, "3 / 4");
assert.equal(navA.keyDown("ArrowLeft"), true);
assert.equal(positionA.textContent, "2 / 4");
nextA.click();
nextA.click();
assert.equal(positionA.textContent, "4 / 4");
assert.equal(nextA.disabled, true);
nextA.click();
assert.equal(positionA.textContent, "4 / 4");
previousA.click();
assert.equal(positionA.textContent, "3 / 4");
const expandControls = expanded.children[1];
const toggle = expandControls.children[0];
assert.equal(toggle.className, "anki-field-list__toggle",
  "expand control lives in the shared control slot");
toggle.click();
assert.equal(renderedItems(expanded)[1].hidden, false);
assert.equal(toggle.getAttribute("aria-expanded"), "true");
toggle.click();
assert.equal(renderedItems(expanded)[1].hidden, true);
assert.deepEqual(
  renderedItems(htmlItems).map((item) => item.innerHTML),
  [
    '<div class="anki-note-field"><p><strong>first</strong></p></div>',
    '<div class="anki-note-field"><p><em>second</em></p></div>'
  ]
);
window.AnkiTemplate.renderFieldLists(document);
assert.equal(toggle.listeners.click.length, 1);
document.currentScript = new FakeElement("script");
vm.runInThisContext(__RUNTIME__);
assert.equal(toggle.listeners.click.length, 1);
assert.equal(nextA.listeners.click.length, 1);
assert.equal(navA.listeners.keydown.length, 1);
"""
            node_program = node_program.replace("__RUNTIME__", json.dumps(embedded))
            result = subprocess.run(
                ["node"],
                input=node_program,
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_audio_replay_uses_one_visible_audio_in_active_or_next_section(self):
        if not shutil.which("node"):
            self.skipTest("node is not installed")
        runtime = generator.ANKI_TEMPLATE_JS_BOOTSTRAP + generator.INTERACTION_RUNTIME_JS
        custom_javascript = (
            ROOT / "tests/fixtures/component_mode/javascript.js"
        ).read_text(encoding="utf-8")
        node_program = r"""
const assert = require("node:assert/strict");
const vm = require("vm");

class FakeElement {
  constructor(tagName, attributes, rect) {
    this.tagName = tagName.toLowerCase();
    this.attributes = Object.assign({}, attributes || {});
    this.children = [];
    this.parentNode = null;
    this.hidden = false;
    this.rect = rect || { top: 10, bottom: 30, left: 0, right: 320, width: 320, height: 20 };
    this.cssDisplay = "";
    this.cssVisibility = "";
    this.listeners = {};
  }
  getAttribute(name) {
    return Object.prototype.hasOwnProperty.call(this.attributes, name)
      ? this.attributes[name] : null;
  }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  appendChild(child) { child.parentNode = this; this.children.push(child); return child; }
  addEventListener(name, handler) {
    (this.listeners[name] || (this.listeners[name] = [])).push(handler);
  }
  click() { (this.listeners.click || []).forEach((handler) => handler({ target: this })); }
  getBoundingClientRect() { return this.rect; }
  matches(selector) {
    return selector.split(",").some((part) => {
      const current = part.trim();
      if (current[0] === ".") {
        return (this.attributes.class || "").split(/\s+/).includes(current.slice(1));
      }
      if (current[0] === "[") {
        const name = current.slice(1, current.indexOf("]")).split("=")[0].trim();
        return Object.prototype.hasOwnProperty.call(this.attributes, name);
      }
      return this.tagName === current.toLowerCase();
    });
  }
  querySelectorAll(selector) {
    const found = [];
    const pending = this.children.slice();
    while (pending.length) {
      const node = pending.shift();
      if (node.matches(selector)) found.push(node);
      pending.unshift(...node.children);
    }
    return found;
  }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
}
class FakeDocument extends FakeElement {
  constructor() { super("document"); }
  replaceChildren(...children) {
    this.children.forEach((child) => { child.parentNode = null; });
    this.children = [];
    children.forEach((child) => this.appendChild(child));
  }
}
function section(top, bottom) {
  return new FakeElement("section", { class: "anki-component" }, {
    top, bottom, height: bottom - top, left: 0, right: 320, width: 320
  });
}
function card(...sections) {
  const root = new FakeElement("main", { class: "anki-component-card--back" });
  sections.forEach((item) => root.appendChild(item));
  return root;
}
function audio(tagName, attributes, onPlay) {
  const element = new FakeElement(tagName, attributes, {
    top: 210, bottom: 235, height: 25, left: 8, right: 200, width: 192
  });
  if (tagName === "audio") element.play = onPlay;
  else element.addEventListener("click", onPlay);
  return element;
}

const document = new FakeDocument();
global.document = document;
global.window = globalThis;
window.innerHeight = 500;
window.innerWidth = 320;
window.getComputedStyle = (element) => ({
  display: element.cssDisplay || (element.hidden ? "none" : "block"),
  visibility: element.cssVisibility || "visible"
});
vm.runInThisContext(__RUNTIME__);
vm.runInThisContext(__CUSTOM_JS__);
const api = window.AnkiTemplate;
api.configureInteractions({ keyboard: [], user_actions: { "1": "audio.replay" } });

let previousPlays = 0;
let hiddenPlays = 0;
let currentPlays = 0;
let secondCurrentPlays = 0;
let hiddenFollowingPlays = 0;
let followingPlays = 0;

const previous = section(30, 110);
previous.appendChild(audio("audio", { class: "gw-word-audio" }, () => { previousPlays += 1; }));

const active = section(190, 310);
const stepList = new FakeElement("div", {
  "data-anki-list": "",
  "data-display-mode": "step"
});
const hiddenStep = new FakeElement("li");
hiddenStep.hidden = true;
hiddenStep.appendChild(audio("audio", {}, () => { hiddenPlays += 1; }));
const currentStep = new FakeElement("li");
currentStep.appendChild(audio("audio", {}, () => { currentPlays += 1; }));
currentStep.appendChild(audio("a", { class: "replay-button" }, () => { secondCurrentPlays += 1; }));
stepList.appendChild(hiddenStep);
stepList.appendChild(currentStep);
active.appendChild(stepList);

const hiddenFollowing = section(320, 390);
hiddenFollowing.cssDisplay = "none";
hiddenFollowing.appendChild(audio("audio", {}, () => { hiddenFollowingPlays += 1; }));

const following = section(330, 430);
following.appendChild(audio("a", { "data-anki-audio": "" }, () => { followingPlays += 1; }));
document.replaceChildren(card(previous, active, hiddenFollowing, following));

assert.equal(api.dispatchAction("audio.replay"), true);
assert.equal(currentPlays, 1, "the current visible step item should play");
assert.equal(secondCurrentPlays, 0, "one action must play only one audio item");
assert.equal(hiddenPlays, 0, "hidden step items must be skipped");
assert.equal(hiddenFollowingPlays, 0, "audio inside display:none sections must be skipped");
assert.equal(followingPlays, 0, "the active section takes priority over later sections");
assert.equal(previousPlays, 0, "audio before the active section must not be selected");

assert.equal(window.customActions.replayWord(), true);
assert.equal(currentPlays, 2, "the custom replay alias must use the same active-audio selection");
assert.equal(secondCurrentPlays, 0);

currentStep.hidden = true;
assert.equal(api.dispatchAction("audio.replay"), true, "missing active audio should fall forward");
assert.equal(followingPlays, 1, "the next visible section should supply the fallback audio");
assert.equal(previousPlays, 0, "fallback must not wrap backward");

following.hidden = true;
assert.equal(api.dispatchAction("audio.replay"), false, "no visible audio after the active section returns false");
assert.equal(previousPlays, 0, "an earlier audio item must not be replayed as a fallback");

let expandCurrentPlays = 0;
let expandHiddenPlays = 0;
const expandSection = section(190, 310);
const expandList = new FakeElement("div", {
  "data-anki-list": "",
  "data-display-mode": "expand"
});
const visibleExpandedItem = new FakeElement("li");
visibleExpandedItem.appendChild(audio("a", { class: "replay-button" }, () => { expandCurrentPlays += 1; }));
const collapsedItem = new FakeElement("li");
collapsedItem.hidden = true;
collapsedItem.appendChild(audio("audio", {}, () => { expandHiddenPlays += 1; }));
expandList.appendChild(visibleExpandedItem);
expandList.appendChild(collapsedItem);
expandSection.appendChild(expandList);
document.replaceChildren(card(expandSection));

assert.equal(api.dispatchAction("audio.replay"), true);
assert.equal(expandCurrentPlays, 1, "the visible expand item should play");
assert.equal(expandHiddenPlays, 0, "collapsed expand items must be skipped");
""";
        node_program = node_program.replace(
            "__RUNTIME__", json.dumps(runtime)
        ).replace(
            "__CUSTOM_JS__", json.dumps(custom_javascript)
        )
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
    "data-item-label": scope, "data-item-style": "example",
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
assert.equal(examplesPosition.textContent, "2 / 4");
assert.equal(definitionsPosition.textContent, "1 / 2");
const input = new FakeElement("input");
document.dispatchKey("ArrowRight", { target: input });
assert.equal(examplesPosition.textContent, "2 / 4");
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
assert.equal(examplesPosition.textContent, "3 / 4");
window.userJs3();
assert.equal(definitionsPosition.textContent, "2 / 2");
assert.doesNotThrow(() => window.userJs4());

// Re-evaluating the layer and reconfiguring a reused WebView keeps one key listener.
vm.runInThisContext(__RUNTIME__);
window.AnkiTemplate.configureInteractions(config);
assert.equal(document.listeners.keydown.length, 1);
document.dispatchKey("ArrowRight");
assert.equal(examplesPosition.textContent, "4 / 4");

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
assert.equal(frontPosition.textContent, "1 / 2");
assert.equal(backPosition.textContent, "2 / 3");
assert.equal(document.listeners.keydown.length, 1);
""";
        node_program = node_program.replace(
            "__RUNTIME__",
            'require("node:fs").readFileSync(process.argv[1], "utf8")',
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            runtime_path = Path(temp_dir) / "interaction-runtime.js"
            runtime_path.write_text(runtime, encoding="utf-8")
            result = subprocess.run(
                ["node", "-e", node_program, str(runtime_path)],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
        self.assertEqual(result.returncode, 0, result.stderr)


    def test_hint_component_validates_and_generates_front_markup(self):
        config = {
            "schema_version": 3,
            "name": "Hint Example",
            "field_content": {
                "Hints": {
                    "format": "delimited",
                    "shape": "list",
                    "separator": "|",
                }
            },
            "front": [
                {"type": "term", "field": "Term"},
                {
                    "type": "hint",
                    "field": "Hints",
                    "placeholder": "?",
                    "behavior": "cycle",
                },
            ],
            "back": [{"type": "term", "field": "Term"}],
        }

        field_names, front, _, _, _ = generator.validate_component_config(config)
        self.assertEqual(field_names, ["Term", "Hints"])
        hint = front[1]
        self.assertEqual(hint["behavior"], "cycle")
        self.assertEqual(hint["placeholder"], "?")
        self.assertEqual(hint["field_content"]["separator"], "|")

        with tempfile.TemporaryDirectory() as directory:
            output = generator.generate_component_template(config, directory)
            front_html = (output / "front.html").read_text(encoding="utf-8")
            back_html = (output / "back.html").read_text(encoding="utf-8")
            javascript = (output / "javascript.js").read_text(encoding="utf-8")
            stylesheet = (output / "styling.css").read_text(encoding="utf-8")
            self.assertIn("{{#Hints}}", front_html)
            self.assertIn('data-anki-hint', front_html)
            self.assertIn('data-behavior="cycle"', front_html)
            self.assertIn('data-placeholder="?"', front_html)
            self.assertIn('{{text:Hints}}', front_html)
            self.assertIn("function renderHints", javascript)
            self.assertIn("function renderHints", front_html)
            self.assertNotIn("data-anki-hint", back_html)
            self.assertIn(".anki-hint__button", stylesheet)
            scope_selector = _card_scope_selector(self, front_html)
            self.assertIn(".nightMode " + scope_selector + ",\n.night_mode " + scope_selector + " {", stylesheet)
            self.assertIn("Hints", (output / "INSTALL.txt").read_text(encoding="utf-8"))

        invalid_behavior = dict(config)
        invalid_behavior["front"] = [
            config["front"][0],
            dict(config["front"][1], behavior="loop"),
        ]
        with self.assertRaisesRegex(ValueError, r"front\[1\]\.behavior"):
            generator.validate_component_config(invalid_behavior)

        invalid_placeholder = dict(config)
        invalid_placeholder["front"] = [
            config["front"][0],
            dict(config["front"][1], placeholder="  "),
        ]
        with self.assertRaisesRegex(ValueError, r"front\[1\]\.placeholder"):
            generator.validate_component_config(invalid_placeholder)

        missing_descriptor = dict(config)
        missing_descriptor.pop("field_content")
        with self.assertRaisesRegex(ValueError, r"field_content"):
            generator.validate_component_config(missing_descriptor)

    def test_hint_uses_open_editorial_reveal_row_and_clear_terminal_state(self):
        theme = ROOT / "src/anki_template_generator/assets/themes/editorial"
        hint_css = (theme / "hint.css").read_text(encoding="utf-8")
        lexical_shell = (theme / "lexicographic-shell.css").read_text(encoding="utf-8")

        self.assertIn("border-top: 1px solid var(--atg-color-border);", hint_css)
        self.assertIn("border-bottom: 1px solid var(--atg-color-border);", hint_css)
        self.assertIn("background: transparent;", hint_css)
        self.assertIn("min-height: var(--atg-control-min-height);", hint_css)
        self.assertIn('font-family: Georgia, "Times New Roman", serif;', hint_css)
        self.assertIn('content: "›";', hint_css)
        self.assertIn(".anki-hint__button:disabled {", hint_css)
        self.assertIn("color: var(--atg-color-text-muted);", hint_css)
        self.assertIn("opacity: 1;", hint_css)
        self.assertIn(
            '.anki-component--hint[data-atg-active-section="true"]', hint_css
        )
        self.assertNotIn(".anki-hint__button", lexical_shell)

    def test_hint_runtime_handles_empty_single_stop_and_cycle_modes(self):
        if not shutil.which("node"):
            self.skipTest("node is not installed")
        node_program = r"""
const assert = require("node:assert/strict");
const vm = require("node:vm");
class Element {
  constructor(attributes, text) {
    this.attributes = Object.assign({}, attributes || {});
    this.textContent = text || "";
    this.listeners = {};
    this.disabled = false;
    this.removed = false;
  }
  getAttribute(name) {
    return Object.prototype.hasOwnProperty.call(this.attributes, name)
      ? this.attributes[name] : null;
  }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  querySelector(selector) { return this.parts[selector] || null; }
  addEventListener(name, handler) {
    (this.listeners[name] || (this.listeners[name] = [])).push(handler);
  }
  click() {
    if (!this.disabled) (this.listeners.click || []).forEach((handler) => handler());
  }
  remove() { this.removed = true; }
}
function makeHint(behavior, sourceText, placeholder, order) {
  const attributes = {
    "data-separator": "|",
    "data-behavior": behavior,
    "data-placeholder": placeholder || "?"
  };
  if (order) attributes["data-order"] = order;
  const container = new Element(attributes);
  const button = new Element();
  const value = new Element();
  const level = new Element();
  const source = new Element({}, sourceText);
  container.parts = {
    "[data-anki-hint-source]": source,
    "[data-anki-hint-next]": button,
    "[data-anki-hint-value]": value,
    "[data-anki-hint-level]": level
  };
  return { container, button, value, level };
}
const stop = makeHint("stop", "d__ H___|d__ Hund");
const cycle = makeHint("cycle", "eins|zwei");
const single = makeHint("stop", "only one");
const empty = makeHint("cycle", " |  | ");
const random = makeHint("stop", "first|second|third", "", "random");
const containers = [stop.container, cycle.container, single.container, empty.container, random.container];
global.window = globalThis;
global.document = {
  querySelectorAll(selector) {
    return selector === "[data-anki-hint]" ? containers : [];
  }
};
const originalRandom = Math.random;
Math.random = () => 0;
vm.runInThisContext(__BOOTSTRAP__);
vm.runInThisContext(__RUNTIME__);

assert.equal(stop.value.textContent, "?");
assert.equal(stop.level.textContent, "0 / 2");
stop.button.click();
assert.equal(stop.value.textContent, "d__ H___");
assert.equal(stop.level.textContent, "1 / 2");
stop.button.click();
assert.equal(stop.value.textContent, "d__ Hund");
assert.equal(stop.level.textContent, "2 / 2");
assert.equal(stop.button.disabled, true);
stop.button.click();
assert.equal(stop.value.textContent, "d__ Hund");

assert.equal(cycle.value.textContent, "?");
assert.equal(cycle.level.textContent, "0 / 2");
cycle.button.click();
assert.equal(cycle.value.textContent, "eins");
cycle.button.click();
assert.equal(cycle.value.textContent, "zwei");
assert.equal(cycle.level.textContent, "2 / 2");
cycle.button.click();
assert.equal(cycle.value.textContent, "eins");
assert.equal(cycle.level.textContent, "1 / 2");
assert.equal(cycle.button.disabled, false);

assert.equal(single.value.textContent, "?");
assert.equal(single.level.textContent, "0 / 1");
single.button.click();
assert.equal(single.value.textContent, "only one");
assert.equal(single.level.textContent, "1 / 1");
assert.equal(single.button.disabled, true);
assert.equal(empty.container.removed, true);
assert.equal(random.value.textContent, "?");
random.button.click();
assert.equal(random.value.textContent, "second");
assert.equal(random.level.textContent, "1 / 3");
Math.random = originalRandom;
assert.deepEqual(window.AnkiTemplate.splitHints("a\\|b|c", "|"), ["a|b", "c"]);

// Re-running the runtime must not attach a second click handler.
vm.runInThisContext(__RUNTIME__);
assert.equal(stop.button.listeners.click.length, 1);
assert.equal(cycle.button.listeners.click.length, 1);
"""
        node_program = node_program.replace(
            "__BOOTSTRAP__", json.dumps(generator.ANKI_TEMPLATE_JS_BOOTSTRAP)
        ).replace(
            "__RUNTIME__", json.dumps(generator.HINT_COMPONENT_RUNTIME_JS)
        )
        result = subprocess.run(
            ["node", "-e", node_program],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)





class ClozeAndRegexInputTests(unittest.TestCase):
    def _generate(self, config, directory, config_path=None):
        return generator.generate_component_template(
            config, Path(directory, "generated"), config_path=config_path
        )

    def test_text_rich_example_generates_audio_repeatable_runtime(self):
        config_path = ROOT / "examples" / "v3" / "03-text-rich" / "template.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        self.assertNotIn("item_mode", config["field_content"]["Examples"])
        self.assertEqual(config["interaction"]["user_actions"]["1"], "audio.replay")

        with tempfile.TemporaryDirectory() as directory:
            output = self._generate(config, directory, config_path=config_path)
            back = (output / "back.html").read_text(encoding="utf-8")
            self.assertNotIn("data-item-mode", back)
            self.assertIn("splitFieldValue", back)
            self.assertIn('data-anki-action', back)
            self.assertIn("audio.replay", back)


    def test_cloze_component_uses_native_anki_filter_without_javascript(self):
        config = {
            "schema_version": 3,
            "name": "Cloze",
            "front": [{"type": "cloze", "field": "Text"}],
            "back": [{"type": "cloze", "field": "Text"}],
        }
        with tempfile.TemporaryDirectory() as directory:
            output = self._generate(config, directory)
            front = (output / "front.html").read_text(encoding="utf-8")
            back = (output / "back.html").read_text(encoding="utf-8")
            self.assertIn("{{cloze:Text}}", front)
            self.assertIn("{{cloze:Text}}", back)
            self.assertFalse((output / "javascript.js").exists())
            self.assertNotIn("<script", front)
            self.assertNotIn("<script", back)

    def test_regex_input_renders_pattern_field_and_loads_runtime_only_on_used_side(self):
        config = {
            "schema_version": 3,
            "name": "Regex Input",
            "front": [
                {"type": "term", "field": "Term"},
                {"type": "regex_input", "id": "main_qa", "field": "AnswerRegex"},
            ],
            "back": [{"type": "term", "field": "Term"}],
        }
        with tempfile.TemporaryDirectory() as directory:
            output = self._generate(config, directory)
            front = (output / "front.html").read_text(encoding="utf-8")
            back = (output / "back.html").read_text(encoding="utf-8")
            javascript = (output / "javascript.js").read_text(encoding="utf-8")
            stylesheet = (output / "styling.css").read_text(encoding="utf-8")
            scope_selector = _card_scope_selector(self, front)
            self.assertNotIn("{{text:AnswerRegex}}", front)
            self.assertIn("data-anki-regex-answer", front)
            self.assertIn('data-anki-answer-storage-key="atg:qa:main_qa:answer"', front)
            self.assertNotIn("<button", front)
            self.assertNotIn("Проверить", front)
            self.assertIn("function matchesEntireInput", front)
            self.assertNotIn("function matchesEntireInput", back)
            self.assertIn("function matchesEntireInput", javascript)
            self.assertIn(scope_selector + " .anki-component--regex-input", stylesheet)
            self.assertIn(
                ".nightMode " + scope_selector + ",\n.night_mode " + scope_selector + " {",
                stylesheet,
            )
            self.assertIn("- AnswerRegex", (output / "INSTALL.txt").read_text(encoding="utf-8"))

    def test_regex_input_uses_editorial_prompt_input_and_non_color_feedback(self):
        config = {
            "schema_version": 3,
            "name": "Regex Input Editorial",
            "field_content": {
                "Questions": {
                    "format": "delimited",
                    "shape": "list",
                    "separator": "|",
                }
            },
            "front": [{
                "type": "regex_input",
                "id": "main_qa",
                "field": "AnswerRegex",
                "questions_field": "Questions",
                "placeholder": "Enter answer",
                "label": "Answer",
                "show_label": True,
            }],
            "back": [
                {"type": "term", "field": "Term", "appearance": "compact"},
                {
                    "type": "answer_reveal",
                    "for": "main_qa",
                    "label": "Prompt",
                    "show_label": True,
                },
            ],
        }
        with tempfile.TemporaryDirectory() as directory:
            output = self._generate(config, directory)
            front = (output / "front.html").read_text(encoding="utf-8")
            back = (output / "back.html").read_text(encoding="utf-8")
            stylesheet = (output / "styling.css").read_text(encoding="utf-8")
            scope_selector = _card_scope_selector(self, front)

            self.assertIn('<span class="anki-regex-input__caption">Question</span>', front)
            self.assertIn('<label class="anki-regex-input__form">', front)
            self.assertIn('<span class="anki-regex-input__caption">Answer</span>', front)
            self.assertIn('placeholder="Enter answer"', front)
            self.assertIn('<span class="anki-answer-reveal__caption">Prompt</span>', back)

            self.assertIn(
                scope_selector + " .anki-regex-input__questions-list "
                ".anki-field-list__item--question",
                stylesheet,
            )
            self.assertIn(
                scope_selector + " .anki-answer-reveal__question-list "
                ".anki-field-list__item--question",
                stylesheet,
            )
            self.assertIn(scope_selector + " .anki-regex-input__answer", stylesheet)
            self.assertIn(
                scope_selector + " .anki-regex-input__answer::placeholder",
                stylesheet,
            )
            self.assertIn("min-height: var(--atg-control-min-height);", stylesheet)
            self.assertIn(
                "border-bottom: 1px solid var(--atg-color-border-input);",
                stylesheet,
            )
            self.assertIn(
                "outline: var(--atg-focus-ring-width) solid var(--atg-color-focus);",
                stylesheet,
            )
            for state, decoration in (
                ("correct", "solid"),
                ("incorrect", "dashed"),
                ("error", "dotted"),
            ):
                state_selector = (
                    scope_selector
                    + f' .anki-component--term[data-answer-state="{state}"] h1'
                )
                rule_start = stylesheet.index(state_selector + " {")
                rule_end = stylesheet.index("}", rule_start)
                self.assertIn(
                    f"text-decoration-style: {decoration};",
                    stylesheet[rule_start:rule_end],
                )

            self.assertIn(
                scope_selector
                + ' .anki-component--answer-reveal[data-atg-active-section="true"]',
                stylesheet,
            )
            self.assertIn(
                "border-top: 1px solid var(--atg-color-active-marker);",
                stylesheet,
            )
            self.assertIn("box-shadow: none;", stylesheet)
            self.assertIn(
                scope_selector
                + '.anki-component-card--back > .anki-component--term[data-atg-active-section="true"]',
                stylesheet,
            )
            self.assertIn(".anki-regex-input__caption", stylesheet)
            self.assertIn(
                scope_selector
                + ' .anki-component--answer-reveal[data-atg-active-section="true"] .anki-answer-reveal__question',
                stylesheet,
            )
            self.assertIn(
                "border-bottom: 1px solid var(--atg-color-border);",
                stylesheet,
            )
            self.assertIn(
                "font-family: Georgia, \"Times New Roman\", serif;",
                stylesheet,
            )
            self.assertIn(
                "font-size: clamp(1.1rem, 2.1vw, 1.24rem);",
                stylesheet,
            )

            self.assertNotIn("<button", front)
            self.assertNotIn("Проверить", front)

    def test_regex_input_example_places_question_before_back_answer(self):
        config_path = ROOT / "tests/fixtures/regex_input/template.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        self.assertEqual(
            [component["type"] for component in config["back"]],
            ["answer_reveal", "term"],
        )
        with tempfile.TemporaryDirectory() as directory:
            output = self._generate(config, directory)
            back = (output / "back.html").read_text(encoding="utf-8")
            self.assertLess(
                back.index("data-anki-answer-question-list"),
                back.index("anki-component--term"),
            )

    def test_regex_input_supports_multiple_questions_for_one_answer(self):
        config = {
            "schema_version": 3,
            "name": "Regex Input Questions",
            "field_content": {
                "Questions": {
                    "format": "delimited",
                    "shape": "list",
                    "separator": "|",
                }
            },
            "front": [
                {"type": "term", "field": "Term"},
                {
                    "type": "regex_input",
                    "id": "main_qa",
                    "field": "AnswerRegex",
                    "questions_field": "Questions",
                },
            ],
            "back": [
                {"type": "term", "field": "Term"},
                {"type": "answer_reveal", "for": "main_qa"},
            ],
        }
        field_names, front_components, _, _, _ = generator.validate_component_config(config)
        self.assertIn("Questions", field_names)
        self.assertEqual(
            front_components[1]["questions_field_content"]["separator"], "|"
        )

        with tempfile.TemporaryDirectory() as directory:
            output = self._generate(config, directory)
            front = (output / "front.html").read_text(encoding="utf-8")
            back = (output / "back.html").read_text(encoding="utf-8")
            javascript = (output / "javascript.js").read_text(encoding="utf-8")
            stylesheet = (output / "styling.css").read_text(encoding="utf-8")

            self.assertIn("{{#Questions}}", front)
            self.assertIn("{{Questions}}", front)
            self.assertNotIn("{{text:Questions}}", front)
            self.assertIn('data-separator="|"', front)
            self.assertIn('data-display-mode="all"', front)
            self.assertIn("data-anki-random-question", front)
            self.assertIn('data-item-style="question"', front)
            self.assertIn("function renderFieldLists", front)
            self.assertIn("data-anki-answer-question-list", back)
            self.assertIn("data-anki-answer-result", back)
            self.assertIn("{{text:AnswerRegex}}", back)
            self.assertNotIn("{{Answer}}", back)
            self.assertIn("function renderFieldLists", back)
            self.assertIn("function renderFieldLists", javascript)
            self.assertIn(".anki-field-list__item--question", stylesheet)
            self.assertIn("- Questions", (output / "INSTALL.txt").read_text(encoding="utf-8"))

    @unittest.skipUnless(shutil.which("node"), "Node.js is not installed")
    def test_regex_input_selects_exactly_one_random_question(self):
        runtime = ROOT / "src/anki_template_generator/assets/runtime/regex_input.js"
        script = """
const assert = require("node:assert/strict");
global.window = global;
global.document = { querySelectorAll: () => [] };
require(process.argv[1]);

const items = [{hidden: false}, {hidden: false}, {hidden: false}];
const container = {querySelectorAll: () => items};
const originalRandom = Math.random;

Math.random = () => 0.6;
assert.equal(window.AnkiTemplate.selectOneQuestion(container), 1);
assert.deepEqual(items.map((item) => item.hidden), [true, false, true]);

Math.random = () => 0;
assert.equal(window.AnkiTemplate.selectOneQuestion(container), 0);
assert.deepEqual(items.map((item) => item.hidden), [false, true, true]);

assert.equal(window.AnkiTemplate.selectOneQuestion({querySelectorAll: () => []}), -1);
Math.random = originalRandom;
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(runtime)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_regex_input_renders_html_questions_on_front_and_back(self):
        config = {
            "schema_version": 3,
            "name": "Regex Input HTML Questions",
            "field_content": {
                "Questions": {
                    "format": "delimited",
                    "shape": "list",
                    "separator": "|",
                }
            },
            "front": [
                {
                    "type": "regex_input",
                    "id": "main_qa",
                    "field": "AnswerRegex",
                    "questions_field": "Questions",
                }
            ],
            "back": [
                {"type": "term", "field": "Term"},
                {"type": "answer_reveal", "for": "main_qa"},
            ],
        }
        with tempfile.TemporaryDirectory() as directory:
            output = self._generate(config, directory)
            front = (output / "front.html").read_text(encoding="utf-8")
            back = (output / "back.html").read_text(encoding="utf-8")
            stylesheet = (output / "styling.css").read_text(encoding="utf-8")

            for markup in (front, back):
                self.assertIn("{{Questions}}", markup)
                self.assertNotIn("{{text:Questions}}", markup)
                self.assertNotIn("data-item-mode", markup)
                self.assertNotIn('data-preserve-html-wrappers="true"', markup)

            self.assertIn(".anki-regex-input__questions-list img", stylesheet)
            self.assertIn(".anki-answer-reveal__question-list img", stylesheet)
            self.assertIn("max-width: 100%;", stylesheet)
            self.assertIn("height: auto;", stylesheet)

    def test_regex_input_questions_field_requires_delimited_list_content(self):
        config = {
            "schema_version": 3,
            "name": "Regex Input Questions",
            "front": [
                {
                    "type": "regex_input",
                    "field": "AnswerRegex",
                    "questions_field": "Questions",
                }
            ],
            "back": [{"type": "term", "field": "Term"}],
        }
        with self.assertRaisesRegex(ValueError, "questions_field.*field_content"):
            generator.validate_component_config(config)

        config["field_content"] = {
            "Questions": {
                "format": "delimited",
                "shape": "list",
                "separator": "|",
            }
        }
        _, front_components, _, _, _ = generator.validate_component_config(config)
        self.assertEqual(front_components[0]["questions_field_content"]["shape"], "list")

        config["field_content"]["Questions"]["item_mode"] = "html"
        with self.assertRaisesRegex(ValueError, "Unsupported option.*item_mode"):
            generator.validate_component_config(config)
        config["field_content"]["Questions"].pop("item_mode")
        config["front"][0]["questions_field"] = "AnswerRegex"
        with self.assertRaisesRegex(ValueError, "must be different"):
            generator.validate_component_config(config)

    def test_field_content_rejects_regex_pattern_field_descriptor(self):
        config = {
            "schema_version": 3,
            "name": "Regex Pattern Field Content",
            "field_content": {
                "AnswerRegex": {
                    "format": "anki_html",
                    "shape": "single",
                }
            },
            "front": [{"type": "regex_input", "field": "AnswerRegex"}],
            "back": [{"type": "term", "field": "Term"}],
        }
        with self.assertRaisesRegex(
            ValueError, "field_content.*not used by a component that supports"
        ):
            generator.validate_component_config(config)

    def test_regex_input_validates_placeholder(self):
        config = {
            "schema_version": 3,
            "name": "Regex Input",
            "front": [{"type": "regex_input", "field": "AnswerRegex", "placeholder": " "}],
            "back": [{"type": "regex_input", "field": "AnswerRegex"}],
        }
        with self.assertRaisesRegex(ValueError, "placeholder.*non-empty string"):
            generator.validate_component_config(config)

    def test_cloze_rejects_unknown_options(self):
        config = {
            "schema_version": 3,
            "name": "Cloze",
            "front": [{"type": "cloze", "field": "Text", "placeholder": "x"}],
            "back": [{"type": "cloze", "field": "Text"}],
        }
        with self.assertRaisesRegex(ValueError, "Unsupported option"):
            generator.validate_component_config(config)

    @unittest.skipUnless(shutil.which("node"), "Node.js is not installed")
    def test_regex_runtime_uses_full_match_and_supports_inline_flags(self):
        runtime = ROOT / "src/anki_template_generator/assets/runtime/regex_input.js"
        script = """
const assert = require("assert");
global.window = global;
global.document = { querySelectorAll: () => [] };
require(process.argv[1]);
const api = window.AnkiTemplate;
assert.strictEqual(api.matchesEntireInput("(der\\\\s*)?Hund", "der Hund"), true);
assert.strictEqual(api.matchesEntireInput("(der\\\\s*)?Hund", "Hund"), true);
assert.strictEqual(api.matchesEntireInput("/(der\\\\s*)?Hund/i", "DER HUND"), true);
assert.strictEqual(api.matchesEntireInput("/Hund/i", "Hund!"), false);
assert.strictEqual(api.matchesEntireInput("Hund", "my Hund"), false);
assert.strictEqual(api.matchesEntireInput("a/b", "a/b"), true);
assert.throws(() => api.matchesEntireInput("/Hund/ii", "Hund"), /повторно/);
assert.throws(() => api.matchesEntireInput("/(/", "x"), SyntaxError);
assert.throws(() => api.matchesEntireInput("/Hund/g", "Hund"), /флаги/);
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(runtime)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which("node"), "Node.js is not installed")
    def test_regex_runtime_reports_malformed_pattern_without_throwing_out_of_ui(self):
        runtime = ROOT / "src/anki_template_generator/assets/runtime/regex_input.js"
        script = """
const assert = require("assert");
global.window = global;
global.document = { querySelectorAll: () => [] };
require(process.argv[1]);
assert.throws(() => window.AnkiTemplate.matchesEntireInput("/(/", "x"), SyntaxError);
assert.throws(() => window.AnkiTemplate.matchesEntireInput("", "x"), /пустое/);
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(runtime)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_item_mode_is_not_a_supported_field_content_option(self):
        config = {
            "schema_version": 3,
            "name": "Unsupported Item Mode",
            "field_content": {
                "Definitions": {
                    "format": "delimited",
                    "shape": "list",
                    "separator": "|",
                    "item_mode": "html",
                }
            },
            "front": [{"type": "term", "field": "Term"}],
            "back": [{"type": "definition_list", "field": "Definitions"}],
        }
        with self.assertRaisesRegex(ValueError, "Unsupported option.*item_mode"):
            generator.validate_component_config(config)

    def test_repeatable_order_defaults_to_random_and_original_can_be_selected(self):
        config = {
            "schema_version": 3,
            "name": "List Order",
            "field_content": {
                "Definitions": {
                    "format": "delimited",
                    "shape": "list",
                    "separator": "|",
                }
            },
            "front": [{"type": "term", "field": "Term"}],
            "back": [{"type": "definition_list", "field": "Definitions"}],
        }
        _, _, back, _, _ = generator.validate_component_config(config)
        self.assertEqual(back[0]["order"], "random")
        with tempfile.TemporaryDirectory() as directory:
            output = self._generate(config, directory)
            markup = (output / "back.html").read_text(encoding="utf-8")
            self.assertIn('data-order="random"', markup)

        config["back"][0]["order"] = "original"
        _, _, back, _, _ = generator.validate_component_config(config)
        self.assertEqual(back[0]["order"], "original")
        with tempfile.TemporaryDirectory() as directory:
            output = self._generate(config, directory)
            markup = (output / "back.html").read_text(encoding="utf-8")
            self.assertIn('data-order="original"', markup)

        config["back"][0]["order"] = "reverse"
        with self.assertRaisesRegex(ValueError, r"order"):
            generator.validate_component_config(config)

    @unittest.skipUnless(shutil.which("node"), "Node.js is not installed")
    def test_repeatable_runtime_shuffles_random_lists_and_keeps_original_lists(self):
        runtime = ROOT / "src/anki_template_generator/assets/runtime/repeatable.js"
        script = r"""
const assert = require("node:assert/strict");
const vm = require("node:vm");
class Element {
  constructor(attributes, text) {
    this.attributes = Object.assign({}, attributes || {});
    this.children = [];
    this.parentNode = null;
    this.className = "";
    this.hidden = false;
    this.disabled = false;
    this._text = text || "";
    this._html = this._text;
  }
  get innerHTML() { return this._html; }
  set innerHTML(value) { this.children = []; this._html = String(value); this._text = this._html; }
  getAttribute(name) { return Object.hasOwn(this.attributes, name) ? this.attributes[name] : null; }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  get firstChild() { return this.children[0] || null; }
  get textContent() { return this.children.length ? this.children.map((child) => child.textContent).join("") : this._text; }
  set textContent(value) { this.children = []; this._text = String(value); }
  appendChild(child) { child.parentNode = this; this.children.push(child); return child; }
  removeChild(child) { this.children.splice(this.children.indexOf(child), 1); child.parentNode = null; }
  querySelector() { return null; }
}
const randomList = new Element({
  "data-anki-list": "",
  "data-separator": "|",
  "data-display-mode": "all",
  "data-order": "random"
}, "one|two|three");
const originalList = new Element({
  "data-anki-list": "",
  "data-separator": "|",
  "data-display-mode": "all",
  "data-order": "original"
}, "one|two|three");
global.window = globalThis;
global.AnkiTemplate = global.AnkiTemplate || {};
global.document = {
  querySelectorAll(selector) {
    return selector === "[data-anki-list]" ? [randomList, originalList] : [];
  },
  createElement() { return new Element(); }
};
const originalRandom = Math.random;
Math.random = () => 0;
vm.runInThisContext(require("node:fs").readFileSync(process.argv[1], "utf8"));
const values = (list) => list.children[0].children.map((item) => item.textContent);
assert.deepEqual(values(randomList), ["two", "three", "one"]);
assert.deepEqual(values(originalList), ["one", "two", "three"]);
Math.random = originalRandom;
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(runtime)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_hint_order_defaults_to_original_and_random_can_be_selected(self):
        config = {
            "schema_version": 3,
            "name": "Hint Order",
            "field_content": {
                "Hints": {
                    "format": "delimited",
                    "shape": "list",
                    "separator": "|",
                }
            },
            "front": [{"type": "hint", "field": "Hints"}],
            "back": [{"type": "term", "field": "Term"}],
        }
        _, front, _, _, _ = generator.validate_component_config(config)
        self.assertEqual(front[0]["order"], "original")
        with tempfile.TemporaryDirectory() as directory:
            output = self._generate(config, directory)
            markup = (output / "front.html").read_text(encoding="utf-8")
            self.assertIn('data-order="original"', markup)

        config["front"][0]["order"] = "random"
        _, front, _, _, _ = generator.validate_component_config(config)
        self.assertEqual(front[0]["order"], "random")
        with tempfile.TemporaryDirectory() as directory:
            output = self._generate(config, directory)
            markup = (output / "front.html").read_text(encoding="utf-8")
            self.assertIn('data-order="random"', markup)

        config["front"][0]["order"] = "reverse"
        with self.assertRaisesRegex(ValueError, r"order"):
            generator.validate_component_config(config)

    def test_answer_reveal_links_front_question_and_preserves_compact_term(self):
        config = {
            "schema_version": 3,
            "name": "Question Answer Pair",
            "field_content": {
                "Questions": {
                    "format": "delimited",
                    "shape": "list",
                    "separator": "|",
                }
            },
            "front": [
                {"type": "term", "field": "Term"},
                {
                    "type": "regex_input",
                    "id": "main_qa",
                    "field": "AnswerRegex",
                    "questions_field": "Questions",
                },
            ],
            "back": [
                {"type": "term", "field": "Term", "appearance": "compact"},
                {"type": "answer_reveal", "for": "main_qa"},
            ],
        }
        field_names, _, back, _, _ = generator.validate_component_config(config)
        self.assertEqual(field_names, ["Term", "AnswerRegex", "Questions"])
        self.assertEqual(back[1]["questions_field"], "Questions")
        with tempfile.TemporaryDirectory() as directory:
            output = self._generate(config, directory)
            front = (output / "front.html").read_text(encoding="utf-8")
            back_markup = (output / "back.html").read_text(encoding="utf-8")
            javascript = (output / "javascript.js").read_text(encoding="utf-8")
            self.assertIn('data-anki-question-storage-key="atg:qa:main_qa:question-index"', front)
            self.assertIn('data-order="original"', front)
            self.assertIn('data-anki-answer-reveal', back_markup)
            self.assertIn('data-anki-question-storage-key="atg:qa:main_qa:question-index"', back_markup)
            self.assertIn("{{Questions}}", back_markup)
            self.assertNotIn("{{text:Questions}}", back_markup)
            self.assertIn("{{text:AnswerRegex}}", back_markup)
            self.assertIn("data-anki-answer-result", back_markup)
            self.assertNotIn("{{Answer}}", back_markup)
            self.assertIn("anki-component--term-compact", back_markup)
            scope_selector = _card_scope_selector(self, back_markup)
            self.assertIn(
                scope_selector + ".anki-component-card--back > .anki-component--term + "
                ".anki-component--answer-reveal,",
                (output / "styling.css").read_text(encoding="utf-8"),
            )
            self.assertIn(
                scope_selector + ".anki-component-card--back > .anki-component--answer-reveal + "
                ".anki-component--term {",
                (output / "styling.css").read_text(encoding="utf-8"),
            )
            self.assertIn("margin-top: 0.45rem;", (output / "styling.css").read_text(encoding="utf-8"))
            self.assertIn("function safeStorageSet", front)
            self.assertIn("function restoreQuestionSelection", back_markup)
            self.assertIn("function renderFieldLists", back_markup)
            self.assertIn("function renderAnswerReveals", back_markup)
            self.assertIn("Questions", (output / "INSTALL.txt").read_text(encoding="utf-8"))
            self.assertNotIn("\n- Answer\n", (output / "INSTALL.txt").read_text(encoding="utf-8"))

    def test_answer_reveal_rejects_missing_or_incompatible_regex_input_link(self):
        config = {
            "schema_version": 3,
            "name": "Invalid QA Link",
            "field_content": {
                "Questions": {
                    "format": "delimited",
                    "shape": "list",
                    "separator": "|",
                }
            },
            "front": [{
                "type": "regex_input",
                "id": "main_qa",
                "field": "AnswerRegex",
                "questions_field": "Questions",
            }],
            "back": [{"type": "answer_reveal", "for": "missing"}],
        }
        with self.assertRaisesRegex(ValueError, r"must reference a Regex Input"):
            generator.validate_component_config(config)

        config["back"][0]["for"] = "main_qa"
        config["front"][0].pop("questions_field")
        config["field_content"] = {}
        with self.assertRaisesRegex(ValueError, r"questions_field"):
            generator.validate_component_config(config)

        config["front"][0]["questions_field"] = "Questions"
        config["field_content"] = {
            "Questions": {
                "format": "delimited",
                "shape": "list",
                "separator": "|",
            }
        }
        config["back"][0]["field"] = "Term"
        with self.assertRaisesRegex(ValueError, r"field.*not used by answer_reveal"):
            generator.validate_component_config(config)

    def test_answer_reveal_requires_one_unambiguous_pair_and_back_term(self):
        base = {
            "schema_version": 3,
            "name": "Single QA Pair",
            "field_content": {
                "Questions": {
                    "format": "delimited",
                    "shape": "list",
                    "separator": "|",
                }
            },
            "front": [{
                "type": "regex_input",
                "id": "main_qa",
                "field": "AnswerRegex",
                "questions_field": "Questions",
            }],
            "back": [
                {"type": "term", "field": "Term"},
                {"type": "answer_reveal", "for": "main_qa"},
            ],
        }
        generator.validate_component_config(base)

        duplicate_reveal = json.loads(json.dumps(base))
        duplicate_reveal["back"].append(
            {"type": "answer_reveal", "for": "main_qa"}
        )
        with self.assertRaisesRegex(ValueError, "exactly one component"):
            generator.validate_component_config(duplicate_reveal)

        multiple_inputs = json.loads(json.dumps(base))
        multiple_inputs["front"].append(
            {"type": "regex_input", "field": "OtherPattern"}
        )
        with self.assertRaisesRegex(ValueError, "exactly one Regex Input"):
            generator.validate_component_config(multiple_inputs)

        missing_term = json.loads(json.dumps(base))
        missing_term["back"] = [
            {"type": "answer_reveal", "for": "main_qa"}
        ]
        with self.assertRaisesRegex(ValueError, "exactly one Term"):
            generator.validate_component_config(missing_term)

        multiple_terms = json.loads(json.dumps(base))
        multiple_terms["back"].append(
            {"type": "term", "field": "OtherTerm"}
        )
        with self.assertRaisesRegex(ValueError, "exactly one Term"):
            generator.validate_component_config(multiple_terms)

    def test_component_examples_use_current_schema_and_hide_regex_answer_on_front(self):
        rich_config_path = ROOT / "examples" / "v3" / "03-text-rich" / "template.json"
        rich_config = json.loads(rich_config_path.read_text(encoding="utf-8"))
        self.assertEqual(rich_config["schema_version"], 3)
        with tempfile.TemporaryDirectory() as directory:
            self._generate(rich_config, directory, config_path=rich_config_path)

        regex_config_path = ROOT / "examples" / "v3" / "04-answer-regex" / "template.json"
        regex_config = json.loads(regex_config_path.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as directory:
            output = self._generate(regex_config, directory, config_path=regex_config_path)
            front = (output / "front.html").read_text(encoding="utf-8")
            back = (output / "back.html").read_text(encoding="utf-8")
            self.assertNotIn("{{Term}}", front)
            self.assertIn("{{Term}}", back)
            install = (output / "INSTALL.txt").read_text(encoding="utf-8")
            self.assertLess(install.index("- AnswerRegex"), install.index("- Questions"))
            self.assertLess(install.index("- Questions"), install.index("- Term"))


    @unittest.skipUnless(shutil.which("node"), "Node.js is not installed")
    def test_regex_input_storage_restores_selected_question_and_falls_back_safely(self):
        runtime = ROOT / "src/anki_template_generator/assets/runtime/regex_input.js"
        script = r"""
const assert = require("node:assert/strict");
global.window = globalThis;
const values = new Map();
Object.defineProperty(globalThis, "localStorage", {
  configurable: true,
  value: {
    setItem(key, value) { values.set(String(key), String(value)); },
    getItem(key) { return values.has(String(key)) ? values.get(String(key)) : null; }
  }
});
global.document = { querySelectorAll: () => [] };
require(process.argv[1]);
const api = window.AnkiTemplate;
const key = "atg:qa:main_qa:question-index";
const front = [{hidden: false}, {hidden: false}, {hidden: false}];
const back = [{hidden: false}, {hidden: false}, {hidden: false}];
const frontContainer = { querySelectorAll: () => front };
const backContainer = { querySelectorAll: () => back };
const originalRandom = Math.random;
Math.random = () => 0.6;
assert.equal(api.selectOneQuestion(frontContainer, key), 1);
assert.equal(api.safeStorageGet(key), "1");
assert.equal(api.restoreQuestionSelection(backContainer, key), 1);
assert.deepEqual(back.map((item) => item.hidden), [true, false, true]);

Object.defineProperty(globalThis, "localStorage", {
  configurable: true,
  get() { throw new Error("storage disabled"); }
});
Math.random = () => 0.9;
assert.equal(api.safeStorageSet(key, "2"), false);
assert.equal(api.safeStorageGet(key), null);
assert.equal(api.selectOneQuestion(frontContainer, key), 0);
assert.deepEqual(front.map((item) => item.hidden), [false, true, true]);
assert.equal(api.restoreQuestionSelection(backContainer, key), 0);
assert.deepEqual(back.map((item) => item.hidden), [false, true, true]);
Math.random = originalRandom;
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(runtime)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


    def test_regex_input_is_minimal_and_has_no_submit_control(self):
        config = {
            "schema_version": 3,
            "name": "Minimal Regex Input",
            "field_content": {
                "Questions": {
                    "format": "delimited",
                    "shape": "list",
                    "separator": "|",
                }
            },
            "front": [{
                "type": "regex_input",
                "id": "qa",
                "field": "AnswerRegex",
                "questions_field": "Questions",
            }],
            "back": [
                {"type": "term", "field": "Term"},
                {
                    "type": "answer_reveal",
                    "for": "qa",
                },
            ],
        }
        with tempfile.TemporaryDirectory() as directory:
            output = self._generate(config, directory)
            front = (output / "front.html").read_text(encoding="utf-8")
            back = (output / "back.html").read_text(encoding="utf-8")
            self.assertIn('type="text"', front)
            self.assertNotIn("anki-regex-input__caption", front)
            self.assertNotIn("Your answer", front)
            self.assertNotIn("placeholder=", front)
            self.assertNotIn("anki-answer-reveal__caption", back)
            self.assertIn('data-anki-answer-storage-key="atg:qa:qa:answer"', front)
            self.assertNotIn("<button", front)
            self.assertNotIn("<form", front)
            self.assertNotIn("Проверить", front)
            self.assertNotIn("data-anki-regex-result", front)

    def test_component_interaction_accepts_section_and_active_list_actions(self):
        config = {
            "schema_version": 3,
            "name": "Navigation",
            "field_content": {
                "Definitions": {
                    "format": "delimited",
                    "shape": "list",
                    "separator": "|",
                }
            },
            "front": [{"type": "term", "field": "Term"}],
            "back": [
                {
                    "type": "definition_list",
                    "field": "Definitions",
                    "display": {"mode": "step"},
                }
            ],
            "interaction": {
                "keyboard": [
                    {"key": "ArrowLeft", "action": "list.active.previous", "prevent_default": True},
                    {"key": "ArrowRight", "action": "list.active.next", "prevent_default": True},
                    {"key": "ArrowUp", "shift": True, "action": "card.section_previous", "prevent_default": True},
                    {"key": "ArrowDown", "shift": True, "action": "card.section_next", "prevent_default": True},
                ],
                "user_actions": {
                    "2": "card.section_previous",
                    "3": "card.section_next",
                    "4": "list.active.previous",
                    "5": "list.active.next",
                },
                "debug": True,
            },
        }
        normalized = generator.validate_component_config(config)
        self.assertEqual(
            normalized[4]["user_actions"],
            {
                "2": "card.section_previous",
                "3": "card.section_next",
                "4": "list.active.previous",
                "5": "list.active.next",
            },
        )
        self.assertTrue(normalized[4]["debug"])
        self.assertEqual(
            [binding["action"] for binding in normalized[4]["keyboard"]],
            [
                "list.active.previous",
                "list.active.next",
                "card.section_previous",
                "card.section_next",
            ],
        )
        self.assertEqual(
            [binding["shift"] for binding in normalized[4]["keyboard"]],
            [False, False, True, True],
        )

        invalid_debug = dict(
            config,
            interaction=dict(config["interaction"], debug="enabled"),
        )
        with self.assertRaisesRegex(ValueError, "interaction.debug.*boolean"):
            generator.validate_component_config(invalid_debug)

        no_step_list = dict(
            config,
            back=[
                {
                    "type": "definition_list",
                    "field": "Definitions",
                    "display": {"mode": "all"},
                }
            ],
            interaction=dict(config["interaction"], keyboard=[]),
        )
        with self.assertRaisesRegex(ValueError, "unavailable action.*list.active.previous"):
            generator.validate_component_config(no_step_list)

        expand_only = dict(
            config,
            back=[
                {
                    "type": "definition_list",
                    "field": "Definitions",
                    "display": {"mode": "expand", "initial_visible": 1},
                }
            ],
            interaction=dict(config["interaction"], keyboard=[]),
        )
        expand_normalized = generator.validate_component_config(expand_only)
        self.assertEqual(
            expand_normalized[4]["user_actions"]["4"], "list.active.previous"
        )
        self.assertEqual(
            expand_normalized[4]["user_actions"]["5"], "list.active.next"
        )

        hint_only = dict(
            config,
            field_content={
                "Hints": {
                    "format": "delimited",
                    "shape": "list",
                    "separator": "|",
                }
            },
            front=[{"type": "hint", "field": "Hints"}],
            back=[],
        )
        hint_normalized = generator.validate_component_config(hint_only)
        self.assertEqual(
            hint_normalized[4]["user_actions"]["5"], "list.active.next"
        )
        self.assertEqual(
            hint_normalized[4]["user_actions"]["4"], "list.active.previous"
        )

    def test_component_navigation_and_active_list_actions(self):
        if not shutil.which("node"):
            self.skipTest("node is not installed")
        runtime = (
            generator.ANKI_TEMPLATE_JS_BOOTSTRAP
            + generator.INTERACTION_RUNTIME_JS
            + generator.FIELD_LIST_RENDERER_JS
            + generator.HINT_COMPONENT_RUNTIME_JS
        )
        node_program = r"""
const assert = require("node:assert/strict");
const vm = require("vm");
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
    this.rect = null;
    this.scrollOptions = null;
  }
  getAttribute(name) { return Object.hasOwn(this.attributes, name) ? this.attributes[name] : null; }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  removeAttribute(name) { delete this.attributes[name]; }
  hasAttribute(name) { return Object.hasOwn(this.attributes, name); }
  get firstChild() { return this.children[0] || null; }
  get textContent() { return this.children.length ? this.children.map((child) => child.textContent).join("") : this._text; }
  set textContent(value) { this.children = []; this._text = String(value); this._html = this._text; }
  get innerHTML() { return this._html; }
  set innerHTML(value) { this.children = []; this._html = String(value); this._text = this._html; }
  appendChild(child) {
    if (child.parentNode) child.parentNode.removeChild(child);
    child.parentNode = this;
    this.children.push(child);
    return child;
  }
  insertBefore(child, reference) {
    if (child.parentNode) child.parentNode.removeChild(child);
    const index = reference ? this.children.indexOf(reference) : -1;
    child.parentNode = this;
    if (index < 0) this.children.push(child);
    else this.children.splice(index, 0, child);
    return child;
  }
  removeChild(child) { this.children.splice(this.children.indexOf(child), 1); child.parentNode = null; return child; }
  addEventListener(name, handler) { (this.listeners[name] || (this.listeners[name] = [])).push(handler); }
  click() { if (!this.disabled) (this.listeners.click || []).forEach((handler) => handler({ target: this })); }
  getBoundingClientRect() { return this.rect || { top: 0, bottom: 0, height: 0, width: 0 }; }
  scrollIntoView(options) { this.scrollOptions = options; }
  matches(selector) {
    return selector.split(",").some((part) => {
      const current = part.trim();
      if (current[0] === ".") return this.className.split(/\s+/).includes(current.slice(1));
      if (current[0] === "[") {
        const attr = current.slice(1, current.indexOf("]")).split("=")[0].replace(/['"]/g, "").trim();
        return this.hasAttribute(attr);
      }
      return this.tagName === current.toLowerCase();
    });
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
    for (let node = this; node; node = node.parentNode) {
      if (node.matches(selector)) return node;
    }
    return null;
  }
}
class FakeDocument extends FakeElement {
  constructor() { super("document"); }
  createElement(tag) { return new FakeElement(tag); }
  replaceChildren(...children) { this.children = []; children.forEach((child) => this.appendChild(child)); }
}
function makeList(scope, value) {
  return new FakeElement("div", {
    "data-anki-list": "",
    "data-separator": "|",
    "data-display-mode": "step",
    "data-item-label": scope,
    "data-item-style": "example",
    "data-anki-action-scope": scope
  }, value);
}
function makeSection(top, bottom, scope, value) {
  const section = new FakeElement("section", { class: "anki-component" });
  section.rect = { top, bottom, height: bottom - top, width: 320 };
  const list = scope ? makeList(scope, value) : null;
  const heading = list ? new FakeElement("div", { class: "anki-component__heading" }) : null;
  const headingCopy = heading
    ? new FakeElement("div", { class: "anki-component__heading-copy" })
    : null;
  const controls = heading
    ? new FakeElement("div", {
        class: "anki-field-list__controls",
        "data-atg-list-controls": ""
      })
    : null;
  if (heading) {
    heading.appendChild(headingCopy);
    heading.appendChild(controls);
    section.appendChild(heading);
  }
  if (list) section.appendChild(list);
  return { section, list, heading, controls };
}
function makeHint(top, bottom, value) {
  const section = new FakeElement("section", {
    class: "anki-component anki-component--hint",
    "data-anki-hint": "",
    "data-separator": "|",
    "data-behavior": "stop",
    "data-order": "original",
    "data-placeholder": "?"
  });
  section.rect = { top, bottom, height: bottom - top, width: 320 };
  const source = new FakeElement("span", { "data-anki-hint-source": "" }, value);
  const button = new FakeElement("button", { "data-anki-hint-next": "" });
  const hintValue = new FakeElement("span", { "data-anki-hint-value": "" });
  const level = new FakeElement("span", { "data-anki-hint-level": "" });
  section.appendChild(source);
  section.appendChild(button);
  section.appendChild(hintValue);
  section.appendChild(level);
  return { section, button, hintValue, level };
}
function makeCard(side, sections) {
  const root = new FakeElement("main", { class: "anki-component-card--" + side });
  sections.forEach((section) => root.appendChild(section.section || section));
  return root;
}
const document = new FakeDocument();
global.document = document;
global.window = globalThis;
window.innerHeight = 500;

const front = makeSection(200, 300, "examples", "front one|front two");
const term = makeSection(-250, -150, null, null);
term.section.className = "anki-component anki-component--term";
const definitions = makeSection(-100, 0, "definitions", "first|second");
const examples = makeSection(180, 280, "examples", "one|two|three");
const mnemonics = makeSection(400, 500, "mnemonics", "memory one|memory two");
mnemonics.list.attributes["data-display-mode"] = "expand";
mnemonics.list.attributes["data-initial-visible"] = "1";
const richContent = makeSection(520, 620, null, null);
richContent.section.className = "anki-component anki-component--rich-content";
const frontCard = makeCard("front", [front]);
const backCard = makeCard("back", [term, definitions, examples, mnemonics, richContent]);
document.replaceChildren(frontCard, backCard);

vm.runInThisContext(__RUNTIME__);
const api = window.AnkiTemplate;
const initiallyHiddenPanel = backCard.querySelector("[data-atg-debug-panel]");
assert.ok(initiallyHiddenPanel, "diagnostics initialize without an interaction.debug setting");
assert.equal(initiallyHiddenPanel.hidden, true, "diagnostics panel starts hidden");
assert.equal(typeof api.reportDiagnostic, "function", "components can report diagnostics");
assert.equal(typeof api.openDiagnostics, "function", "diagnostics can be opened programmatically");
api.renderFieldLists(document);
api.configureInteractions({
  debug: true,
  keyboard: [
    { key: "ArrowLeft", action: "list.active.previous", ctrl: false, alt: false, shift: false, prevent_default: true },
    { key: "ArrowRight", action: "list.active.next", ctrl: false, alt: false, shift: false, prevent_default: true },
    { key: "ArrowUp", action: "card.section_previous", ctrl: false, alt: false, shift: true, prevent_default: true },
    { key: "ArrowDown", action: "card.section_next", ctrl: false, alt: false, shift: true, prevent_default: true }
  ],
  user_actions: {
    "2": "card.section_previous",
    "3": "card.section_next",
    "4": "list.active.previous",
    "5": "list.active.next"
  }
});

const debugPanel = backCard.querySelector("[data-atg-debug-panel]");
assert.ok(debugPanel, "diagnostics runtime should render its hidden panel");
assert.equal(backCard.children[backCard.children.length - 1], debugPanel, "debug panel should be appended as an overlay, not inserted into card flow");
assert.equal(debugPanel.hidden, false, "explicit debug configuration opens the panel");
const normalDown = {
  key: "ArrowDown", shiftKey: false, ctrlKey: false, altKey: false,
  target: document, cancelable: true, defaultPrevented: false,
  preventDefault() { this.defaultPrevented = true; }
};
(document.listeners.keydown || []).forEach((handler) => handler(normalDown));
assert.equal(normalDown.defaultPrevented, false, "plain Down remains available for scrolling");
function pressKey(key, shiftKey, modifiers) {
  const event = Object.assign({
    key, shiftKey: Boolean(shiftKey), ctrlKey: false, altKey: false,
    metaKey: false, target: document, cancelable: true, defaultPrevented: false,
    preventDefault() { this.defaultPrevented = true; }
  }, modifiers || {});
  (document.listeners.keydown || []).forEach((handler) => handler(event));
  return event;
}
assert.match(debugPanel.textContent, /no callback received yet/);
assert.match(debugPanel.textContent, /Active section: Examples/);
assert.match(debugPanel.textContent, /Active list target: Examples/);
assert.equal(examples.section.getAttribute("data-atg-debug-active"), "true");

const definitionsPosition = definitions.section.querySelector("[data-anki-list-step-position]");
const examplesPosition = examples.section.querySelector("[data-anki-list-step-position]");
const frontPosition = front.section.querySelector("[data-anki-list-step-position]");
assert.equal(definitionsPosition.textContent, "1 / 2");
assert.equal(examplesPosition.textContent, "1 / 3");
assert.equal(frontPosition.textContent, "1 / 2");
assert.ok(api.getAvailableActions().includes("card.section_next"));
assert.ok(api.getAvailableActions().includes("list.active.previous"));

assert.equal(window.userJs2(), true);
assert.match(debugPanel.textContent, /Last User Action: slot 2 \(userJs2\) -> card.section_previous : SUCCESS/);
assert.equal(definitions.section.scrollOptions.behavior, "smooth");
assert.equal(definitions.section.scrollOptions.block, "center");
assert.equal(window.userJs3(), true);
assert.equal(examples.section.scrollOptions.block, "center");

assert.equal(window.userJs5(), true);
assert.equal(examplesPosition.textContent, "2 / 3");
assert.equal(frontPosition.textContent, "1 / 2");
assert.equal(pressKey("ArrowLeft", false).defaultPrevented, true);
assert.equal(examplesPosition.textContent, "1 / 3");
assert.equal(pressKey("ArrowRight", false).defaultPrevented, true);
assert.equal(examplesPosition.textContent, "2 / 3");
assert.equal(pressKey("ArrowDown", true).defaultPrevented, true);
assert.equal(mnemonics.section.scrollOptions.block, "center");
assert.match(debugPanel.textContent, /Active section: Mnemonics/);
const mnemonicToggle = mnemonics.section.querySelector("[data-anki-list-toggle]");
assert.ok(mnemonicToggle, "expand-mode list should have a Show more toggle");
assert.equal(mnemonicToggle.parentNode, mnemonics.controls,
  "Show more should share the component heading control slot");
assert.equal(mnemonics.heading.getAttribute("data-atg-list-navigation"), "",
  "a heading with controls stays visible when its label is hidden");
const examplesNavigation = examples.section.querySelector("[data-anki-list-step-navigation]");
assert.ok(examplesNavigation, "step navigation should render");
assert.equal(examplesNavigation.parentNode, examples.controls,
  "step navigation should share the component heading control slot");
assert.equal(mnemonicToggle.getAttribute("aria-expanded"), "false");
assert.equal(window.userJs5(), true, "right action expands an expand-mode list");
assert.equal(mnemonicToggle.getAttribute("aria-expanded"), "true");
assert.equal(mnemonicToggle.textContent, "Show less");
assert.equal(window.userJs4(), true, "left action collapses an expanded list");
assert.equal(mnemonicToggle.getAttribute("aria-expanded"), "false");
assert.equal(mnemonicToggle.textContent, "Show 1 more");
assert.equal(pressKey("ArrowUp", true).defaultPrevented, true);
assert.equal(examples.section.scrollOptions.block, "center");
definitions.section.rect = { top: 200, bottom: 300, height: 100, width: 320 };
examples.section.rect = { top: 350, bottom: 450, height: 100, width: 320 };
api.refreshInteractionDebug(true);
assert.match(debugPanel.textContent, /Active section: Definitions/);
assert.equal(window.userJs5(), true);
assert.equal(definitionsPosition.textContent, "2 / 2");
assert.match(debugPanel.textContent, /Active section: Definitions/, "content actions must not switch the active section");
assert.match(debugPanel.textContent, /Active list target: Definitions/);
assert.equal(definitions.section.getAttribute("data-atg-debug-active"), "true");
assert.equal(examples.section.getAttribute("data-atg-debug-active"), null);
assert.equal(window.userJs4(), true);
assert.equal(definitionsPosition.textContent, "1 / 2");
assert.equal(window.userJs4(), false, "left action stops at the first item");

term.section.rect = { top: -700, bottom: -600, height: 100, width: 320 };
definitions.section.rect = { top: -500, bottom: -400, height: 100, width: 320 };
examples.section.rect = { top: -300, bottom: -200, height: 100, width: 320 };
mnemonics.section.rect = { top: 200, bottom: 300, height: 100, width: 320 };
richContent.section.rect = { top: 520, bottom: 620, height: 100, width: 320 };
backCard.rect = { top: -700, bottom: 620, height: 1320, width: 320 };
api.refreshInteractionDebug(true);
assert.match(debugPanel.textContent, /Active section: Mnemonics/);
assert.equal(mnemonics.section.getAttribute("data-atg-active-section"), "true");
assert.equal(window.userJs3(), true, "next navigation reaches the final Rich Content section");
assert.equal(richContent.section.scrollOptions.block, "center");

// At the actual bottom of the card, the last section cannot be centered. It
// must remain active instead of snapping back to the penultimate section.
mnemonics.section.rect = { top: 100, bottom: 210, height: 110, width: 320 };
richContent.section.rect = { top: 400, bottom: 500, height: 100, width: 320 };
backCard.rect = { top: -700, bottom: 500, height: 1200, width: 320 };
api.refreshInteractionDebug(true);
assert.match(debugPanel.textContent, /Active section: Rich Content/);
assert.equal(richContent.section.getAttribute("data-atg-active-section"), "true");
assert.equal(mnemonics.section.getAttribute("data-atg-active-section"), null);
assert.equal(api.dispatchAction("card.section_next"), false, "the final Rich Content section has no next section");

// A visible component near the top edge remains selectable when no component crosses the center line.
backCard.rect = { top: 0, bottom: 1200, height: 1200, width: 320 };
term.section.rect = { top: 12, bottom: 84, height: 72, width: 320 };
mnemonics.section.rect = { top: 560, bottom: 640, height: 80, width: 320 };
richContent.section.rect = { top: 560, bottom: 640, height: 80, width: 320 };
api.refreshInteractionDebug(true);
assert.match(debugPanel.textContent, /Active section: Term/);
assert.equal(term.section.getAttribute("data-atg-active-section"), "true");

// On Front, the same active navigation actions reveal and rewind Hint levels.
const frontTerm = new FakeElement("section", { class: "anki-component" });
frontTerm.rect = { top: -100, bottom: 0, height: 100, width: 320 };
const frontHint = makeHint(200, 300, "hint one|hint two|hint three");
frontHint.section.setAttribute("data-behavior", "cycle");
document.replaceChildren(makeCard("front", [frontTerm, frontHint.section]));
api.renderHints(document);
assert.equal(frontHint.level.textContent, "0 / 3");
assert.equal(window.userJs4(), false, "Hint placeholder is not a navigable state");
assert.equal(frontHint.hintValue.textContent, "?");
assert.equal(frontHint.level.textContent, "0 / 3");
assert.equal(window.userJs5(), true);
assert.equal(frontHint.hintValue.textContent, "hint one");
const frontDebugPanel = document.querySelector("[data-atg-debug-panel]");
assert.ok(frontDebugPanel, "debug panel should follow the active card side");
assert.match(frontDebugPanel.textContent, /FRONT/);
assert.match(frontDebugPanel.textContent, /Active section: Hint/);
assert.equal(frontHint.level.textContent, "1 / 3");
assert.equal(window.userJs5(), true);
assert.equal(frontHint.hintValue.textContent, "hint two");
assert.equal(window.userJs4(), true);
assert.equal(frontHint.hintValue.textContent, "hint one");
assert.equal(window.userJs4(), false, "Hint navigation stops at the first revealed hint");
assert.equal(frontHint.hintValue.textContent, "hint one");
assert.equal(frontHint.level.textContent, "1 / 3");

api.configureInteractions({
  debug: false,
  keyboard: [
    { key: "F8", action: "diagnostics.toggle", ctrl: false, alt: false, shift: false, prevent_default: true }
  ],
  user_actions: {
    "2": "card.section_previous",
    "3": "card.section_next",
    "4": "list.active.previous",
    "5": "list.active.next",
    "6": "diagnostics.toggle"
  }
});
const hiddenDebugPanel = document.querySelector("[data-atg-debug-panel]");
assert.ok(hiddenDebugPanel, "diagnostics stay installed when the panel is closed");
assert.equal(hiddenDebugPanel.hidden, true, "diagnostics panel is hidden by default");
assert.equal(frontHint.section.getAttribute("data-atg-active-section"), "true");
assert.equal(frontHint.section.getAttribute("data-atg-debug-active"), null, "closed diagnostics remove the red debug outline");

const warning = api.reportDiagnostic("WARNING", "MALFORMED_ROW", "Expected two columns", {
  field: "Choices", row: 4, column: 2
});
assert.equal(warning.level, "WARNING");
assert.equal(api.getDiagnostics().length, 1);
assert.equal(hiddenDebugPanel.hidden, true, "reporting diagnostics must not open the panel");
api.openDiagnostics();
assert.equal(hiddenDebugPanel.hidden, false);
assert.match(hiddenDebugPanel.textContent, /MALFORMED_ROW: Expected two columns/);
assert.match(hiddenDebugPanel.textContent, /field=Choices, row=4, column=2/);
api.closeDiagnostics();
assert.equal(hiddenDebugPanel.hidden, true);

for (let index = 0; index < 55; index += 1) {
  api.reportDiagnostic("INFO", "EVENT_" + index, "Bounded history event");
}
assert.equal(api.getDiagnostics().length, 50, "diagnostic history is bounded");
assert.equal(api.getDiagnostics()[0].code, "EVENT_5", "oldest events are discarded");
api.clearDiagnostics();
assert.equal(api.getDiagnostics().length, 0);

const reservedShortcut = pressKey("d", true, { ctrlKey: true });
assert.equal(reservedShortcut.defaultPrevented, false, "ATG does not claim Ctrl+Shift+D");
assert.equal(hiddenDebugPanel.hidden, true, "the reserved Anki shortcut does not open diagnostics");
assert.equal((document.listeners.click || []).length, 0, "diagnostics do not intercept card taps");

assert.ok(api.getAvailableActions().includes("diagnostics.toggle"));
assert.equal(window.userJs6(), true, "User Action 6 opens diagnostics");
assert.equal(hiddenDebugPanel.hidden, false);
assert.match(hiddenDebugPanel.textContent, /Last User Action: slot 6 .*diagnostics.toggle : SUCCESS/);
assert.equal(window.userJs6(), false, "User Action 6 closes diagnostics");
assert.equal(hiddenDebugPanel.hidden, true);

const optionalKeyboardShortcut = pressKey("F8", false);
assert.equal(optionalKeyboardShortcut.defaultPrevented, true, "an explicitly configured shortcut is honored");
assert.equal(hiddenDebugPanel.hidden, false, "a user-configured keyboard binding can open diagnostics");
pressKey("F8", false);
assert.equal(hiddenDebugPanel.hidden, true, "the configured shortcut can toggle diagnostics closed");
""";
        node_program = node_program.replace("__RUNTIME__", json.dumps(runtime))
        result = subprocess.run(
            ["node", "-e", node_program],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

        marker_css = (
            ROOT / "src/anki_template_generator/assets/themes/editorial/components-metadata.css"
        ).read_text(encoding="utf-8")
        self.assertIn(
            '.anki-component[data-atg-active-section="true"] {',
            marker_css,
        )
        self.assertIn("box-shadow: inset 2px 0 0", marker_css)

    @unittest.skipUnless(shutil.which("node"), "Node.js is not installed")

    def test_answer_reveal_checks_saved_input_without_submit_action(self):
        runtime = ROOT / "src/anki_template_generator/assets/runtime/regex_input.js"
        script = r"""
const assert = require("node:assert/strict");
global.window = globalThis;
const values = new Map();
global.localStorage = {
  setItem(key, value) { values.set(String(key), String(value)); },
  getItem(key) { return values.has(String(key)) ? values.get(String(key)) : null; },
  removeItem(key) { values.delete(String(key)); }
};
global.document = { querySelectorAll: () => [] };
require(process.argv[1]);
const api = window.AnkiTemplate;
const key = "atg:qa:main_qa:answer";
const handlers = {};
const input = {
  value: "",
  addEventListener(name, handler) { handlers[name] = handler; }
};
assert.equal(api.bindAnswerInput(input, key), true);
input.value = "Hund";
handlers.input();
assert.equal(api.safeStorageGet(key), "Hund");
assert.equal(api.checkStoredAnswer("/Hund/i", key), "correct");
assert.equal(api.safeStorageGet(key), null);

input.value = "Katze";
handlers.input();
assert.equal(api.checkStoredAnswer("/Hund/i", key), "incorrect");
input.value = "";
handlers.input();
assert.equal(api.checkStoredAnswer("/Hund/i", key), "incorrect");
input.value = "Hund";
handlers.input();
assert.equal(api.checkStoredAnswer("/(/", key), "error");
assert.equal(api.safeStorageGet(key), null);

function makeReveal(patternText, answer, id) {
  const result = {
    textContent: "",
    attributes: {},
    setAttribute(name, value) { this.attributes[name] = value; }
  };
  const term = {
    attributes: {},
    setAttribute(name, value) { this.attributes[name] = value; }
  };
  const card = {
    classList: { contains(name) { return name === "anki-component-card"; } },
    querySelector(selector) {
      return selector === ".anki-component--term" ? term : null;
    }
  };
  const interveningComponent = {parentNode: card};
  if (answer !== null) values.set("atg:qa:" + id + ":answer", answer);
  const container = {
    parentNode: interveningComponent,
    previousElementSibling: {classList: {contains() { return false; }}},
    getAttribute(name) {
      return name === "data-anki-answer-storage-key"
        ? "atg:qa:" + id + ":answer"
        : null;
    },
    querySelector(selector) {
      if (selector === "[data-anki-answer-pattern]") return {textContent: patternText};
      if (selector === "[data-anki-answer-result]") return result;
      return null;
    },
    setAttribute() {}
  };
  return {container, result, term};
}
const correct = makeReveal("^Hund$", "Hund", "correct");
const incorrect = makeReveal("^Hund$", "Katze", "incorrect");
const empty = makeReveal("^Hund$", null, "empty");
const error = makeReveal("(", "Hund", "error");
api.renderAnswerReveals({
  querySelectorAll: () => [correct, incorrect, empty, error].map((item) => item.container)
});
assert.equal(correct.result.textContent, "");
assert.equal(correct.result.attributes["data-state"], "correct");
assert.equal(correct.result.attributes["aria-label"], "Answer matches the expected pattern");
assert.equal(incorrect.result.textContent, "");
assert.equal(incorrect.result.attributes["data-state"], "incorrect");
assert.equal(incorrect.result.attributes["aria-label"], "Answer does not match the expected pattern");
assert.equal(empty.result.textContent, "");
assert.equal(empty.result.attributes["data-state"], "incorrect");
assert.equal(error.result.textContent, "");
assert.equal(error.result.attributes["data-state"], "error");
assert.equal(error.result.attributes["aria-label"], "Regular expression could not be evaluated");
assert.equal(correct.term.attributes["data-answer-state"], "correct");
assert.equal(incorrect.term.attributes["data-answer-state"], "incorrect");
assert.equal(empty.term.attributes["data-answer-state"], "incorrect");
assert.equal(error.term.attributes["data-answer-state"], "error");
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(runtime)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

        css = (
            ROOT / "src/anki_template_generator/assets/themes/editorial/regex-input.css"
        ).read_text(encoding="utf-8")
        question_item_rule = re.search(
            r"__ATG_CARD_SCOPE__ \.anki-regex-input__questions-list "
            r"\.anki-field-list__item--question,\s*"
            r"__ATG_CARD_SCOPE__ \.anki-answer-reveal__question-list "
            r"\.anki-field-list__item--question\s*\{([^}]*)\}",
            css,
        )
        self.assertIsNotNone(question_item_rule)
        for declaration in (
            "margin: 0;",
            "padding: 0;",
            "border: 0;",
            "border-radius: 0;",
            "background: transparent;",
        ):
            self.assertIn(declaration, question_item_rule.group(1))
        self.assertIn(
            '.anki-component--term[data-answer-state] h1 {',
            css,
        )
        self.assertIn('text-decoration-thickness: 0.14em;', css)
        self.assertIn('text-underline-offset: 0.2em;', css)
        self.assertIn('text-decoration-skip-ink: none;', css)
        self.assertIn(
            '.anki-component--term[data-answer-state="correct"] h1 {',
            css,
        )
        self.assertIn(
            '.anki-component--term[data-answer-state="incorrect"] h1 {',
            css,
        )
        self.assertIn(
            '.anki-component--term[data-answer-state="error"] h1 {',
            css,
        )
        self.assertIn('text-decoration-color: var(--atg-color-answer-correct);', css)
        self.assertIn('text-decoration-color: var(--atg-color-answer-incorrect);', css)
        self.assertIn('text-decoration-color: var(--atg-color-answer-error);', css)
        night_mode_css = (
            ROOT / "src/anki_template_generator/assets/themes/editorial/night-mode.css"
        ).read_text(encoding="utf-8")
        self.assertIn('--atg-color-answer-correct: #8ed1a9;', night_mode_css)
        self.assertIn('--atg-color-answer-incorrect: #ffb74d;', night_mode_css)
        self.assertIn('--atg-color-answer-error: #aab4ba;', night_mode_css)
        self.assertNotIn('.anki-answer-reveal__result::before', css)
        self.assertNotIn('border-left-width: 3px;', css)



    def test_local_config_field_is_validated_and_inferred(self):
        config = json.loads(
            (ROOT / "tests/fixtures/local_config/template.json").read_text(encoding="utf-8")
        )
        field_names, _, _, _, _ = generator.validate_component_config(config)
        self.assertEqual(field_names, ["Term", "LocalExamples", "LocalChoices", "CardConfig"])

        invalid = json.loads(json.dumps(config))
        invalid["local_config"]["field"] = "Term"
        with self.assertRaisesRegex(ValueError, "must be separate from component and header fields"):
            generator.validate_component_config(invalid)

        invalid = json.loads(json.dumps(config))
        invalid["local_config"]["extra"] = True
        with self.assertRaisesRegex(ValueError, "Unsupported option.*local_config: extra"):
            generator.validate_component_config(invalid)

        invalid = json.loads(json.dumps(config))
        invalid["field_content"]["CardConfig"] = {
            "format": "delimited", "shape": "list", "separator": "|"
        }
        with self.assertRaisesRegex(ValueError, "cannot also be declared in 'field_content'"):
            generator.validate_component_config(invalid)

    def test_local_config_example_generates_hidden_field_on_front_and_back(self):
        config_path = ROOT / "tests/fixtures/local_config/template.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as directory:
            output = generator.generate_component_template(
                config, directory, config_path
            )
            front = (output / "front.html").read_text(encoding="utf-8")
            back = (output / "back.html").read_text(encoding="utf-8")
            install = (output / "INSTALL.txt").read_text(encoding="utf-8")

        carrier = '<textarea data-atg-local-config hidden>{{text:CardConfig}}</textarea>'
        self.assertIn(carrier, front)
        self.assertIn(carrier, back)
        self.assertIn('data-anki-field="LocalExamples"', front)
        self.assertIn("LOCAL_CONFIG_JSON_INVALID", front)
        self.assertIn("- CardConfig", install)

    def test_collection_validates_table_schema_selection_and_order(self):
        config = {
            "schema_version": 3,
            "name": "Structured Collection",
            "field_content": {
                "Choices": {
                    "format": "delimited",
                    "shape": "table",
                    "row_separator": "\n|",
                    "column_separator": "~",
                    "columns": [
                        {"name": "correct", "type": "boolean"},
                        {"name": "value", "type": "text"},
                    ],
                }
            },
            "front": [{
                "type": "collection",
                "id": "choices",
                "field": "Choices",
                "selection": {"mode": "balanced", "count": 5},
                "show_columns": ["value"],
                "order": "random",
                "display": {"mode": "all"},
            }],
            "back": [{
                "type": "collection",
                "id": "choices",
                "field": "Choices",
                "selection": {"mode": "balanced", "count": 5},
                "show_columns": ["correct", "value"],
                "order": {"by": "value", "direction": "asc"},
                "display": {"mode": "all"},
            }],
        }
        field_names, front, back, _, _ = generator.validate_component_config(config)
        self.assertEqual(field_names, ["Choices"])
        self.assertEqual(front[0]["field_content"]["shape"], "table")
        self.assertEqual(front[0]["selection"], {"mode": "balanced", "count": 5})
        self.assertEqual(front[0]["show_columns"], ["value"])
        self.assertEqual(back[0]["order"], {"by": "value", "direction": "asc"})
        self.assertEqual(back[0]["action_scope"], "choices")

        invalid = json.loads(json.dumps(config))
        invalid["field_content"]["Choices"]["columns"][1]["type"] = "object"
        with self.assertRaisesRegex(ValueError, "must be 'text', 'boolean', or 'number'"):
            generator.validate_component_config(invalid)

        invalid = json.loads(json.dumps(config))
        invalid["front"][0]["show_columns"] = ["missing"]
        with self.assertRaisesRegex(ValueError, "references unknown column"):
            generator.validate_component_config(invalid)

        invalid = json.loads(json.dumps(config))
        invalid["front"][0]["selection"] = {"mode": "balanced", "count": 5}
        invalid["field_content"]["Choices"]["columns"] = [
            {"name": "position", "type": "number"},
            {"name": "value", "type": "text"},
        ]
        invalid["back"][0]["selection"] = {"mode": "balanced", "count": 5}
        with self.assertRaisesRegex(ValueError, "requires exactly one boolean column"):
            generator.validate_component_config(invalid)

        invalid = json.loads(json.dumps(config))
        invalid["back"][0]["selection"] = {"mode": "random", "count": 5}
        with self.assertRaisesRegex(ValueError, "same field and selection"):
            generator.validate_component_config(invalid)

        invalid = json.loads(json.dumps(config))
        invalid["front"][0].pop("id")
        with self.assertRaisesRegex(ValueError, "id.*required"):
            generator.validate_component_config(invalid)

    def test_collection_css_uses_open_editorial_rows_and_typed_columns(self):
        css = (
            ROOT / "src/anki_template_generator/assets/themes/editorial/collection.css"
        ).read_text(encoding="utf-8")
        self.assertIn("Collection — Editorial structured-data composition.", css)
        self.assertIn(".anki-collection .anki-field-list__item--collection {", css)
        self.assertIn("align-items: baseline;", css)
        self.assertIn("border-bottom: 1px solid var(--atg-color-border);", css)
        self.assertIn("flex: 0 0 2.25rem;", css)
        self.assertIn('font-family: Georgia, "Times New Roman", serif;', css)
        self.assertIn("background: transparent;", css)
        self.assertIn(
            ".anki-component--collection[data-atg-active-section=\"true\"]", css
        )
        self.assertNotIn("border-radius: 50%;", css)
        night_mode = (
            ROOT / "src/anki_template_generator/assets/themes/editorial/night-mode.css"
        ).read_text(encoding="utf-8")
        self.assertIn("--atg-color-success-text:", night_mode)
        self.assertIn("--atg-color-error-text:", night_mode)

    @unittest.skipUnless(shutil.which("node"), "Node.js is not installed")

    def test_collection_examples_validate_and_generate_both_sides(self):
        for relative_path in (
            "tests/fixtures/collections/choices/template.json",
            "tests/fixtures/collections/sql-order/template.json",
        ):
            with self.subTest(example=relative_path):
                config_path = ROOT / relative_path
                config = json.loads(config_path.read_text(encoding="utf-8"))
                field_names, front_components, back_components, _, _ = (
                    generator.validate_component_config(config)
                )
                self.assertIn("collection", {item["type"] for item in front_components})
                self.assertIn("collection", {item["type"] for item in back_components})
                self.assertEqual(
                    field_names,
                    ["Question", "Choices"] if "choices" in relative_path else ["Question", "Clauses", "CardConfig"],
                )
                with tempfile.TemporaryDirectory() as directory:
                    output = generator.generate_component_template(
                        config, directory, config_path
                    )
                    front = (output / "front.html").read_text(encoding="utf-8")
                    back = (output / "back.html").read_text(encoding="utf-8")
                    stylesheet = (output / "styling.css").read_text(encoding="utf-8")
                    scope_selector = _card_scope_selector(self, front)
                    self.assertIn("Collection — Editorial structured-data composition.", stylesheet)
                    self.assertIn(scope_selector + " .anki-collection", stylesheet)
                    self.assertNotIn("__ATG_CARD_SCOPE__", stylesheet)
                    self.assertIn('data-anki-collection', front)
                    self.assertIn('data-anki-collection', back)
                    self.assertIn('data-anki-collection-source', front)
                    self.assertIn('aria-hidden="true"', front)
                    self.assertIn('left:-10000px', front)
                    self.assertIn('data-row-separator="&#10;|"', front)
                    self.assertIn('data-column-separator="~"', front)
                    self.assertIn('data-collection-id=', front)
                    self.assertIn('data-column-schema=', back)
                    if "sql-order" in relative_path:
                        self.assertIn("{{text:CardConfig}}", front)
                        self.assertIn("{{text:CardConfig}}", back)

    def test_collection_runtime_parses_rows_selects_balanced_and_restores_front_selection(self):
        runtime = ROOT / "src/anki_template_generator/assets/runtime/repeatable.js"
        script = r"""
const assert = require("node:assert/strict");
const vm = require("node:vm");
class Element {
  constructor(tagName, attributes, text) {
    this.tagName = String(tagName || "div").toLowerCase();
    this.attributes = Object.assign({}, attributes || {});
    this.children = [];
    this.parentNode = null;
    this.className = this.attributes.class || "";
    this.hidden = false;
    this.disabled = false;
    this._text = text || "";
    this.innerText = this._text;
  }
  getAttribute(name) {
    return Object.hasOwn(this.attributes, name) ? this.attributes[name] : null;
  }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  removeAttribute(name) { delete this.attributes[name]; }
  get firstChild() { return this.children[0] || null; }
  get textContent() {
    return this.children.length
      ? this.children.map((child) => child.textContent).join("")
      : this._text;
  }
  set textContent(value) {
    this.children = [];
    this._text = String(value);
    this.innerText = this._text;
  }
  appendChild(child) {
    if (child.parentNode) child.parentNode.removeChild(child);
    child.parentNode = this;
    this.children.push(child);
    return child;
  }
  removeChild(child) {
    const index = this.children.indexOf(child);
    if (index >= 0) this.children.splice(index, 1);
    child.parentNode = null;
    return child;
  }
  matches(selector) {
    if (selector[0] === ".") {
      return this.className.split(/\s+/).includes(selector.slice(1));
    }
    if (selector[0] === "[") {
      const attr = selector.slice(1, selector.indexOf("]")).split("=")[0].replace(/['"\s]/g, "");
      return Object.hasOwn(this.attributes, attr);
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
    for (let node = this; node; node = node.parentNode) {
      if (node.matches(selector)) return node;
    }
    return null;
  }
}
class FakeDocument extends Element {
  constructor() { super("document"); }
  createElement(tagName) { return new Element(tagName); }
  replaceChildren(...children) {
    this.children.slice().forEach((child) => this.removeChild(child));
    children.forEach((child) => this.appendChild(child));
  }
}
const values = new Map();
global.localStorage = {
  setItem(key, value) { values.set(String(key), String(value)); },
  getItem(key) { return values.has(String(key)) ? values.get(String(key)) : null; },
  removeItem(key) { values.delete(String(key)); }
};
const diagnostics = [];
global.window = globalThis;
window.AnkiTemplate = {
  reportDiagnostic(level, code, message, context) {
    diagnostics.push({level, code, message, context});
  }
};
const document = new FakeDocument();
global.document = document;

const columns = [
  {name: "correct", type: "boolean"},
  {name: "value", type: "text"}
];
function makeCollection(side, text, id, order, selectionMode, count, visibleColumns) {
  const root = new Element("main", {
    class: "anki-component-card--" + side
  });
  const component = new Element("section", {class: "anki-component anki-component--collection"});
  const container = new Element("div", {
    "data-anki-list": "",
    "data-anki-collection": "",
    "data-anki-field": "Choices",
    "data-collection-id": id,
    "data-row-separator": "\n|",
    "data-column-separator": "~",
    "data-column-schema": JSON.stringify(columns),
    "data-show-columns": JSON.stringify(visibleColumns),
    "data-selection-mode": selectionMode,
    "data-selection-count": String(count),
    "data-order-mode": order,
    "data-item-style": "collection",
    "data-display-mode": "all",
    "data-anki-action-scope": id
  });
  const source = new Element("div", {
    class: "anki-collection__source",
    "data-anki-collection-source": "",
    "aria-hidden": "true"
  }, text);
  container.appendChild(source);
  component.appendChild(container);
  root.appendChild(component);
  return {root, container};
}
function renderedRows(container) {
  const list = container.querySelector(".anki-field-list__items");
  return list.children.map((item) => item.children.map((cell) => cell.textContent));
}

const source = [
  "| true ~ alpha",
  "| false ~ beta",
  "| true ~ gamma",
  "| false ~ delta",
  "| true ~ epsilon",
  "| false ~ zeta"
].join("\n");
const originalRandom = Math.random;
Math.random = () => 0.99;
const front = makeCollection("front", source, "choices", "random", "balanced", 5, ["value"]);
document.replaceChildren(front.root);
vm.runInThisContext(require("node:fs").readFileSync(process.argv[1], "utf8"));
let frontRows = renderedRows(front.container);
assert.equal(frontRows.length, 5);
const missingSource = makeCollection("front", source, "missing-source", "original", "all", 0, ["correct", "value"]);
const carrier = missingSource.container.querySelector("[data-anki-collection-source]");
missingSource.container.removeChild(carrier);
document.replaceChildren(missingSource.root);
window.AnkiTemplate.renderFieldLists(missingSource.root);
assert.deepEqual(renderedRows(missingSource.container), [], "a missing source carrier must fail closed");
assert.ok(diagnostics.some((event) => event.code === "COLLECTION_SOURCE_MISSING"));
document.replaceChildren(front.root);
assert.equal(front.container.querySelector("[data-anki-collection-source]"), null,
  "the raw source carrier is removed after successful rendering");
assert.ok(frontRows.every((row) => row.length === 1), "Front hides the correctness column");
assert.deepEqual(frontRows.map((row) => row[0]), [
  "alpha", "gamma", "beta", "delta", "zeta"
], "balanced selection should contain two true and three false rows for this deterministic random value");
const saved = JSON.parse(values.get("atg:collection:choices:selection"));
assert.equal(saved.indexes.length, 5);
assert.ok(saved.signature, "selection stores a source signature");

const back = makeCollection("back", source, "choices", "original", "balanced", 5, ["correct", "value"]);
document.replaceChildren(back.root);
window.AnkiTemplate.renderFieldLists(back.root);
const backRows = renderedRows(back.container);
assert.deepEqual(backRows.map((row) => row[1]), [
  "alpha", "beta", "gamma", "delta", "zeta"
], "Back restores the same selected rows and returns them to original order");
assert.deepEqual(backRows.map((row) => row[0]), ["+", "−", "+", "−", "−"]);

const changedBack = makeCollection(
  "back",
  source.replace("epsilon", "changed"),
  "choices",
  "original",
  "balanced",
  5,
  ["correct", "value"]
);
document.replaceChildren(changedBack.root);
window.AnkiTemplate.renderFieldLists(changedBack.root);
assert.ok(diagnostics.some((event) =>
  event.code === "COLLECTION_SELECTION_RESTORE_FAILED"
), "a stored selection must not be reused for changed field data");

const shiftedBack = makeCollection(
  "back",
  source.replace("| false ~ beta", "| maybe ~ inserted invalid row\\n| false ~ beta"),
  "choices",
  "original",
  "balanced",
  5,
  ["correct", "value"]
);
document.replaceChildren(shiftedBack.root);
window.AnkiTemplate.renderFieldLists(shiftedBack.root);
assert.ok(diagnostics.filter((event) =>
  event.code === "COLLECTION_SELECTION_RESTORE_FAILED"
).length >= 2, "inserting an invalid row must also invalidate saved original row indexes");

const malformed = makeCollection(
  "front",
  "| true ~ valid\n| maybe ~ invalid boolean\n| false ~ too ~ many columns\n| false ~ also valid",
  "malformed",
  "original",
  "all",
  0,
  ["correct", "value"]
);
document.replaceChildren(malformed.root);
window.AnkiTemplate.renderFieldLists(malformed.root);
assert.deepEqual(renderedRows(malformed.container), [
  ["+", "valid"],
  ["−", "also valid"]
], "malformed rows are skipped without losing valid rows");
assert.ok(diagnostics.some((event) => event.code === "COLLECTION_ROW_VALUE_INVALID"));
assert.ok(diagnostics.some((event) => event.code === "COLLECTION_ROW_COLUMN_COUNT"));

const sqlColumns = [
  {name: "position", type: "number"},
  {name: "clause", type: "text"}
];
const sql = makeCollection(
  "back",
  "| 10 ~ ORDER BY\n| 2 ~ WHERE\n| 1 ~ FROM",
  "sql",
  "column",
  "all",
  0,
  ["position", "clause"]
);
sql.container.setAttribute("data-column-schema", JSON.stringify(sqlColumns));
sql.container.setAttribute("data-order-by", "position");
sql.container.setAttribute("data-order-direction", "asc");
document.replaceChildren(sql.root);
window.AnkiTemplate.renderFieldLists(sql.root);
assert.deepEqual(renderedRows(sql.container), [
  ["1", "FROM"],
  ["2", "WHERE"],
  ["10", "ORDER BY"]
], "numeric columns sort numerically rather than lexicographically");
assert.equal(values.has("atg:collection:sql:selection"), false,
  "selecting all rows does not require Front/Back persistence");

const allCorrect = makeCollection(
  "front",
  source,
  "all-correct",
  "original",
  "all_correct",
  5,
  ["correct", "value"]
);
document.replaceChildren(allCorrect.root);
window.AnkiTemplate.renderFieldLists(allCorrect.root);
const allCorrectRows = renderedRows(allCorrect.container);
assert.equal(allCorrectRows.length, 5);
assert.equal(allCorrectRows.filter((row) => row[0] === "+").length, 3,
  "all_correct keeps every correct row and fills remaining slots with incorrect rows");

const correctOverflow = makeCollection(
  "front",
  "| true ~ one\n| true ~ two\n| true ~ three\n| true ~ four\n| false ~ five",
  "correct-overflow",
  "original",
  "all_correct",
  3,
  ["correct", "value"]
);
document.replaceChildren(correctOverflow.root);
window.AnkiTemplate.renderFieldLists(correctOverflow.root);
assert.equal(renderedRows(correctOverflow.container).length, 4,
  "all_correct keeps every correct row even when that exceeds the requested count");
assert.ok(diagnostics.some((event) =>
  event.code === "COLLECTION_CORRECT_COUNT_EXCEEDS_LIMIT"
), "correct-row overflow is reported");

const escaped = makeCollection(
  "front",
  "| true ~ A \\~ B",
  "escaped",
  "original",
  "all",
  0,
  ["correct", "value"]
);
document.replaceChildren(escaped.root);
window.AnkiTemplate.renderFieldLists(escaped.root);
assert.deepEqual(renderedRows(escaped.container), [["+", "A ~ B"]]);

const originalReportDiagnostic = window.AnkiTemplate.reportDiagnostic;
const originalConsoleWarn = console.warn;
const fallbackMessages = [];
delete window.AnkiTemplate.reportDiagnostic;
console.warn = (...args) => fallbackMessages.push(args.join(" "));
const quietCollection = makeCollection(
  "front",
  "| true ~ quiet",
  "quiet",
  "original",
  "all",
  0,
  ["correct", "value"]
);
document.replaceChildren(quietCollection.root);
window.AnkiTemplate.renderFieldLists(quietCollection.root);
assert.equal(fallbackMessages.length, 0,
  "normal INFO events must not produce console warnings when diagnostics are unavailable");

const warningCollection = makeCollection(
  "front",
  "| maybe ~ malformed",
  "warning",
  "original",
  "all",
  0,
  ["correct", "value"]
);
document.replaceChildren(warningCollection.root);
window.AnkiTemplate.renderFieldLists(warningCollection.root);
assert.ok(fallbackMessages.some((message) => message.includes("COLLECTION_ROW_VALUE_INVALID")),
  "warnings still fall back to console.warn without the diagnostics collector");
window.AnkiTemplate.reportDiagnostic = originalReportDiagnostic;
console.warn = originalConsoleWarn;

// Per-note CardConfig overrides both collection table separators before parsing.
const localTable = makeCollection(
  "front",
  "# true :: local alpha\n# false :: local beta",
  "local-table",
  "original",
  "all",
  0,
  ["correct", "value"]
);
const localTableConfig = new Element("textarea", {"data-atg-local-config": ""});
localTableConfig.value = JSON.stringify({
  fields: {
    Choices: {row_separator: "\n#", column_separator: "::"}
  }
});
localTable.root.appendChild(localTableConfig);
document.replaceChildren(localTable.root);
window.AnkiTemplate.renderFieldLists(localTable.root);
assert.deepEqual(renderedRows(localTable.container), [
  ["+", "local alpha"],
  ["−", "local beta"]
], "CardConfig changes the row and column separators for a collection");

// Component-ID overrides change Collection selection and keep Front/Back in sync.
// Ordering remains side-specific because a shared collection ID can appear on both sides.
const localSelectionConfig = {
  components: {
    "local-selection": {
      selection: {mode: "random", count: 2},
      front: {order: "original"},
      back: {order: "random"}
    }
  }
};
const localSelectionFront = makeCollection(
  "front", source, "local-selection", "random", "balanced", 5, ["value"]
);
const localSelectionFrontCardConfig = new Element("textarea", {"data-atg-local-config": ""});
localSelectionFrontCardConfig.value = JSON.stringify(localSelectionConfig);
localSelectionFront.root.appendChild(localSelectionFrontCardConfig);
document.replaceChildren(localSelectionFront.root);
window.AnkiTemplate.renderFieldLists(localSelectionFront.root);
assert.equal(localSelectionFront.container.getAttribute("data-selection-mode"), "random");
assert.equal(localSelectionFront.container.getAttribute("data-selection-count"), "2");
assert.equal(localSelectionFront.container.getAttribute("data-order-mode"), "original");
const localSelectionFrontRows = renderedRows(localSelectionFront.container);
assert.equal(localSelectionFrontRows.length, 2, "component selection override changes the chosen row count");

const localSelectionBack = makeCollection(
  "back", source, "local-selection", "original", "balanced", 5, ["correct", "value"]
);
const localSelectionBackCardConfig = new Element("textarea", {"data-atg-local-config": ""});
localSelectionBackCardConfig.value = JSON.stringify(localSelectionConfig);
localSelectionBack.root.appendChild(localSelectionBackCardConfig);
document.replaceChildren(localSelectionBack.root);
window.AnkiTemplate.renderFieldLists(localSelectionBack.root);
assert.equal(localSelectionBack.container.getAttribute("data-selection-mode"), "random");
assert.equal(localSelectionBack.container.getAttribute("data-selection-count"), "2");
assert.equal(localSelectionBack.container.getAttribute("data-order-mode"), "random");
const localSelectionBackRows = renderedRows(localSelectionBack.container);
assert.equal(localSelectionBackRows.length, 2);
assert.deepEqual(
  localSelectionBackRows.map(row => row[1]).sort(),
  localSelectionFrontRows.map(row => row[0]).sort(),
  "Back restores the Front-selected subset while applying its own local order override"
);

// Activity selection uses the same component-ID CardConfig contract.
const localActivityRoot = new Element("main", {class: "anki-component-card--front"});
const localActivityHost = new Element("section", {
  "data-atg-categorize": "",
  "data-atg-activity-config": JSON.stringify({
    id: "city_categories",
    selection: {
      mode: "all",
      min_per_group: 0,
      shuffle_items: false,
      shuffle_groups: false
    }
  })
});
const localActivityCardConfig = new Element("textarea", {"data-atg-local-config": ""});
localActivityCardConfig.value = JSON.stringify({
  components: {
    city_categories: {
      selection: {
        mode: "random",
        count: 3,
        min_per_group: 1,
        shuffle_items: true
      }
    }
  }
});
localActivityRoot.appendChild(localActivityHost);
localActivityRoot.appendChild(localActivityCardConfig);
document.replaceChildren(localActivityRoot);
window.AnkiTemplate.renderFieldLists(localActivityRoot);
const overriddenActivityConfig = JSON.parse(
  localActivityHost.getAttribute("data-atg-activity-config")
);
assert.deepEqual(overriddenActivityConfig.selection, {
  mode: "random",
  count: 3,
  min_per_group: 1,
  shuffle_items: true,
  shuffle_groups: false
}, "Activity overrides merge with template defaults and preserve unspecified options");

// Invalid component overrides leave the template defaults untouched and are diagnosed.
const invalidActivityRoot = new Element("main", {class: "anki-component-card--front"});
const invalidActivityHost = new Element("section", {
  "data-atg-categorize": "",
  "data-atg-activity-config": JSON.stringify({
    id: "invalid_activity",
    selection: {mode: "all", min_per_group: 0, shuffle_items: false, shuffle_groups: false}
  })
});
const invalidActivityCardConfig = new Element("textarea", {"data-atg-local-config": ""});
invalidActivityCardConfig.value = JSON.stringify({
  components: {invalid_activity: {selection: {mode: "random"}}}
});
invalidActivityRoot.appendChild(invalidActivityHost);
invalidActivityRoot.appendChild(invalidActivityCardConfig);
document.replaceChildren(invalidActivityRoot);
window.AnkiTemplate.renderFieldLists(invalidActivityRoot);
assert.equal(
  JSON.parse(invalidActivityHost.getAttribute("data-atg-activity-config")).selection.mode,
  "all",
  "an invalid selection override falls back to the template config"
);
assert.ok(diagnostics.some(event => event.code === "LOCAL_CONFIG_SELECTION_INVALID"),
  "an invalid component selection override is reported through Diagnostics");

// Per-note CardConfig can also override ordinary repeatable list separators.
const localListRoot = new Element("main");
const localListComponent = new Element("section", {class: "anki-component"});
const localList = new Element("div", {
  "data-anki-list": "",
  "data-anki-field": "Examples",
  "data-separator": "|",
  "data-order": "original",
  "data-display-mode": "all",
  "data-item-style": "example",
  "data-item-label": "Example"
});
localList.innerHTML = "first item ~~ second item";
localListComponent.appendChild(localList);
localListRoot.appendChild(localListComponent);
const localListConfig = new Element("textarea", {"data-atg-local-config": ""});
localListConfig.value = JSON.stringify({
  fields: {Examples: {separator: "~~"}}
});
localListRoot.appendChild(localListConfig);
document.replaceChildren(localListRoot);
window.AnkiTemplate.renderFieldLists(localListRoot);
assert.equal(localList.getAttribute("data-separator"), "~~");
assert.equal(localList.querySelector(".anki-field-list__items").children.length, 2);

// Invalid JSON is ignored, the default delimiter remains in use, and Diagnostics gets a warning.
const invalidConfigRoot = new Element("main");
const invalidConfigComponent = new Element("section", {class: "anki-component"});
const invalidConfigList = new Element("div", {
  "data-anki-list": "",
  "data-anki-field": "Examples",
  "data-separator": "|",
  "data-order": "original",
  "data-display-mode": "all",
  "data-item-style": "example",
  "data-item-label": "Example"
});
invalidConfigList.innerHTML = "first | second";
invalidConfigComponent.appendChild(invalidConfigList);
invalidConfigRoot.appendChild(invalidConfigComponent);
const invalidConfigField = new Element("textarea", {"data-atg-local-config": ""});
invalidConfigField.value = "{invalid json";
invalidConfigRoot.appendChild(invalidConfigField);
document.replaceChildren(invalidConfigRoot);
window.AnkiTemplate.renderFieldLists(invalidConfigRoot);
assert.equal(invalidConfigList.getAttribute("data-separator"), "|");
assert.ok(diagnostics.some((event) => event.code === "LOCAL_CONFIG_JSON_INVALID"));
Math.random = originalRandom;
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(runtime)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_component_labels_are_hidden_by_default_and_term_font_size_is_configurable(self):
        config = {
            "schema_version": 3,
            "name": "Visual Options",
            "front": [{"type": "term", "field": "Term"}],
            "back": [{
                "type": "term",
                "field": "Term",
                "font_size": "small",
                "show_label": True,
                "label": "Word",
            }],
        }
        with tempfile.TemporaryDirectory() as directory:
            output = generator.generate_component_template(config, Path(directory))
            front = (output / "front.html").read_text(encoding="utf-8")
            back = (output / "back.html").read_text(encoding="utf-8")
            css = (output / "styling.css").read_text(encoding="utf-8")

        self.assertIn('data-atg-show-label="false"', front)
        self.assertIn('data-atg-font-size="large"', front)
        self.assertIn('<p class="anki-component__eyebrow">TERM</p>', front)
        self.assertIn('data-atg-show-label="true"', back)
        self.assertIn('data-atg-font-size="small"', back)
        self.assertIn('<p class="anki-component__eyebrow">Word</p>', back)
        self.assertIn('font-weight: 400;', css)
        self.assertIn('data-atg-font-size="small"', back)
        self.assertIn('[data-atg-show-label="false"] .anki-component__heading', css)

    def test_local_config_loads_visual_overrides_for_term_only_templates(self):
        config = {
            "schema_version": 3,
            "name": "Term Local Visual",
            "local_config": {"field": "CardConfig"},
            "front": [{"type": "term", "field": "Term"}],
            "back": [{"type": "term", "field": "Term"}],
        }
        with tempfile.TemporaryDirectory() as directory:
            output = generator.generate_component_template(config, Path(directory))
            front = (output / "front.html").read_text(encoding="utf-8")
            back = (output / "back.html").read_text(encoding="utf-8")
            javascript = (output / "javascript.js").read_text(encoding="utf-8")
        self.assertIn("data-atg-local-config", front)
        self.assertIn("function applyLocalCardConfig", front)
        self.assertIn("function applyLocalCardConfig", back)
        self.assertIn("function applyLocalCardConfig", javascript)
        self.assertIn("data-atg-font-size", front)
if __name__ == "__main__":
    unittest.main()
