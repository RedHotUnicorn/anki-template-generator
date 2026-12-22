# Component Mode v4 examples

> **ELI5 —** These files are examples of the new JSON contract. They are schema fixtures, not templates that the v3 generator can install.

| File | What it demonstrates |
|---|---|
| `01-vocabulary.json` | Scalar, List, generic Content and Roles |
| `02-relation-select.json` | Relation with exactly one Source record: the Select case |
| `03-relation-many-to-many.json` | Relation across multiple Source records and many-to-many expected links |
| `04-reorder.json` | Table-backed Reorder task |
| `05-answer-regex.json` | Prompt, text response, Regex evaluation and Back result |
| `06-reveal.json` | Progressive Reveal task |
| `07-native-cloze.json` | Native Anki Cloze adapter |
| `08-randomized-cloze.json` | One random List alternative restored on Back |

All examples use `schema_version: 4`. Relation does not have separate Select and Categorize task types: the number of records in `source_pool` determines whether the task presents one selection prompt or multiple categorization prompts.
