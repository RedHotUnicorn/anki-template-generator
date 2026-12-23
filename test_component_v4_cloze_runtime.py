"""Node-backed tests for Component Mode v4 Randomized Cloze selection/restoration."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / "src" / "anki_template_generator" / "assets" / "runtime"
TOKENIZER = RUNTIME / "table_tokenizer.js"
CONTENT = RUNTIME / "content_v4.js"
PERSISTENCE = RUNTIME / "attempt_persistence.js"
RANDOMIZED = RUNTIME / "randomized_cloze_v4.js"


@unittest.skipUnless(shutil.which("node"), "Node.js is required for Randomized Cloze runtime tests")
class V4RandomizedClozeRuntimeTests(unittest.TestCase):
    def run_runtime(self, action, raw, rendered, random_value=0.5):
        script = r"""
const fs=require("fs"), input=JSON.parse(fs.readFileSync(0,"utf8"));
global.window={};
eval(fs.readFileSync(process.argv[1],"utf8"));
eval(fs.readFileSync(process.argv[2],"utf8"));
eval(fs.readFileSync(process.argv[3],"utf8"));
eval(fs.readFileSync(process.argv[4],"utf8"));
const api=window.AnkiTemplateV4RandomizedCloze;
const config={id:"randomized-cloze",field:"ClozeVariants",separator:"|",mode:"random_one"};
const parsed=api.parseData(config,input.raw,input.rendered,window.AnkiTemplateV4Content.splitList);
if(input.action==="parse") process.stdout.write(JSON.stringify(parsed));
else if(input.action==="persistence") {
 const values={}, storage={
  getItem:k=>Object.prototype.hasOwnProperty.call(values,k)?values[k]:null,
  setItem:(k,v)=>{values[k]=v;}, removeItem:k=>{delete values[k];}
 };
 const identity={cardId:"123456789",taskId:config.id};
 const context={id:config.id,field:config.field,separator:config.separator,raw:parsed.rawItems};
 const started=api.begin(parsed,identity,context,storage,{now:100,random:()=>input.randomValue});
 const restored=api.restore(identity,context,parsed,storage);
 process.stdout.write(JSON.stringify({parsed,started,restored,selected:api.selectedHtml(parsed,restored.ok?restored.state.selectedIndex:-1)}));
} else throw new Error("Unknown action");
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(TOKENIZER), str(CONTENT), str(PERSISTENCE), str(RANDOMIZED)],
            input=json.dumps({"action": action, "raw": raw, "rendered": rendered, "randomValue": random_value}),
            capture_output=True, text=True, check=True,
        )
        return json.loads(result.stdout)

    def test_raw_and_filtered_variants_remain_aligned(self):
        result = self.run_runtime(
            "parse", "A {{c1::cat}}.|A {{c1::dog}}.",
            '<span class="cloze">[...]</span>.|<span class="cloze">[...]</span>.',
        )
        self.assertTrue(result["valid"])
        self.assertEqual(result["count"], 2)

    def test_each_variant_requires_cloze_and_same_ordinal_set(self):
        missing = self.run_runtime("parse", "No marker|{{c1::yes}}", "No marker|yes")
        self.assertFalse(missing["valid"])
        self.assertEqual(missing["errors"][0]["code"], "RANDOM_CLOZE_MARKER_MISSING")
        mismatch = self.run_runtime("parse", "{{c1::one}}|{{c2::two}}", "one|two")
        self.assertFalse(mismatch["valid"])
        self.assertEqual(mismatch["errors"][0]["code"], "RANDOM_CLOZE_ORDINAL_MISMATCH")

    def test_raw_and_filtered_variant_counts_must_match(self):
        result = self.run_runtime("parse", "{{c1::one}}|{{c1::two}}", "one")
        self.assertFalse(result["valid"])
        self.assertEqual(result["errors"][0]["code"], "RANDOM_CLOZE_VARIANTS_INVALID")

    def test_front_selection_is_persisted_and_back_restores_same_variant(self):
        result = self.run_runtime(
            "persistence", "{{c1::cat}}|{{c1::dog}}|{{c1::fox}}",
            "<b>cat</b>|<b>dog</b>|<b>fox</b>", random_value=0.75,
        )
        self.assertTrue(result["started"]["ok"])
        self.assertTrue(result["restored"]["ok"])
        self.assertEqual(result["started"]["state"]["selectedIndex"], 2)
        self.assertEqual(result["restored"]["state"]["selectedIndex"], 2)
        self.assertEqual(result["selected"], "<b>fox</b>")

    def test_changed_note_data_cannot_restore_an_old_selection(self):
        script = r"""
const fs=require("fs");
global.window={};
for(const file of process.argv.slice(1)) eval(fs.readFileSync(file,"utf8"));
const api=window.AnkiTemplateV4RandomizedCloze, split=window.AnkiTemplateV4Content.splitList;
const config={id:"r",field:"F",separator:"|",mode:"random_one"};
const first=api.parseData(config,"{{c1::one}}|{{c1::two}}","one|two",split);
const values={}, storage={getItem:k=>values[k]||null,setItem:(k,v)=>values[k]=v,removeItem:k=>delete values[k]};
const identity={cardId:"1",taskId:"r"};
api.begin(first,identity,{raw:first.rawItems},storage,{now:1,random:()=>0.9});
const changed=api.parseData(config,"{{c1::one}}|{{c1::three}}","one|three",split);
process.stdout.write(JSON.stringify(api.restore(identity,{raw:changed.rawItems},changed,storage)));
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", script, str(TOKENIZER), str(CONTENT), str(PERSISTENCE), str(RANDOMIZED)],
            capture_output=True, text=True, check=True,
        )
        restored = json.loads(result.stdout)
        self.assertFalse(restored["ok"])
        self.assertEqual(restored["reason"], "context_mismatch")


if __name__ == "__main__":
    unittest.main()
