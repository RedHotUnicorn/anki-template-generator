"""Node-backed tests for bounded Component Mode v4 CardConfig overrides."""

import json
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
RUNTIME = (
    ROOT / "src" / "anki_template_generator" / "assets" / "runtime"
    / "card_config_v4.js"
)


@unittest.skipUnless(shutil.which("node"), "Node.js is required for v4 CardConfig runtime tests")
class V4CardConfigRuntimeTests(unittest.TestCase):
    def run_runtime(self, card_config, host_configs):
        script = r"""
const fs = require("fs");
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const diagnostics = [];
global.window = {
  AnkiTemplate: {
    reportDiagnostic: (level, code, message, context) => {
      diagnostics.push({ level, code, message, context: context || null });
    }
  },
  console: console
};
eval(fs.readFileSync(process.argv[1], "utf8"));

function makeHost(attribute, config) {
  const values = {};
  values[attribute] = JSON.stringify(config);
  return {
    getAttribute: name => Object.prototype.hasOwnProperty.call(values, name) ? values[name] : null,
    setAttribute: (name, value) => { values[name] = String(value); },
    readConfig: () => JSON.parse(values[attribute])
  };
}

const hosts = input.hostConfigs.map(item => makeHost(item.attribute, item.config));
const card = {
  querySelector: selector => selector === "[data-atg-local-config]"
    ? { value: input.cardConfig }
    : null,
  querySelectorAll: selector => selector.indexOf("data-atg-v4-") >= 0 ? hosts : []
};
const document = {
  querySelectorAll: selector => selector === ".anki-component-card" ? [card] : []
};
window.AnkiTemplateV4CardConfig.apply(document);
process.stdout.write(JSON.stringify({
  configs: hosts.map(host => host.readConfig()),
  diagnostics: diagnostics
}));
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(RUNTIME)],
            input=json.dumps({
                "cardConfig": card_config,
                "hostConfigs": host_configs,
            }),
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout)

    def test_list_separator_override_is_applied_to_generated_content_config(self):
        result = self.run_runtime(
            '{"fields":{"Examples":{"separator":";"}}}',
            [{
                "attribute": "data-atg-v4-config",
                "config": {
                    "field": "Examples",
                    "shape": "list",
                    "separator": "|",
                    "role": "context",
                },
            }],
        )
        self.assertEqual(result["configs"][0]["separator"], ";")
        self.assertEqual(result["diagnostics"], [])

    def test_table_override_is_atomic_when_separators_overlap(self):
        result = self.run_runtime(
            '{"fields":{"Rows":{"row_separator":"::","column_separator":":"}}}',
            [{
                "attribute": "data-atg-v4-reorder-config",
                "config": {
                    "items": {
                        "field": "Rows",
                        "columns": [{"name": "position"}, {"name": "value"}],
                        "row_separator": "\n|",
                        "column_separator": "~",
                    },
                },
            }],
        )
        self.assertEqual(result["configs"][0]["items"]["row_separator"], "\n|")
        self.assertEqual(result["configs"][0]["items"]["column_separator"], "~")
        self.assertIn(
            "CARD_CONFIG_TABLE_SEPARATORS_OVERLAP",
            [diagnostic["code"] for diagnostic in result["diagnostics"]],
        )

    def test_unsupported_options_discard_the_complete_field_override(self):
        result = self.run_runtime(
            '{"fields":{"Examples":{"separator":";","show_label":false}}}',
            [{
                "attribute": "data-atg-v4-config",
                "config": {"field": "Examples", "shape": "list", "separator": "|"},
            }],
        )
        self.assertEqual(result["configs"][0]["separator"], "|")
        self.assertIn(
            "CARD_CONFIG_OVERRIDE_UNSUPPORTED",
            [diagnostic["code"] for diagnostic in result["diagnostics"]],
        )

    def test_invalid_json_keeps_template_defaults(self):
        result = self.run_runtime(
            "{invalid",
            [{
                "attribute": "data-atg-v4-config",
                "config": {"field": "Examples", "shape": "list", "separator": "|"},
            }],
        )
        self.assertEqual(result["configs"][0]["separator"], "|")
        self.assertIn(
            "CARD_CONFIG_JSON_INVALID",
            [diagnostic["code"] for diagnostic in result["diagnostics"]],
        )


if __name__ == "__main__":
    unittest.main()
