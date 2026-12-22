# Component Mode — Schema v4

> **ELI5 —** V4 describes a card through the shape of its data, the role of displayed content, and the task the learner performs. It is a new contract, not a compatibility layer for v3.

The normative machine-readable definition is [`schemas/component-v4.schema.json`](../schemas/component-v4.schema.json). The examples in [`schemas/examples/`](../schemas/examples/) are canonical fixtures for this contract.

## 1. Version boundary

> **ELI5 —** V3 and v4 are two different formats. V4 does not need to preserve old component names or old JSON structure.

- Component Mode v4 uses `schema_version: 4`.
- V3 remains the current generator's accepted format until the v4 implementation replaces it.
- V4 is intentionally breaking. No automatic v3-to-v4 migration is part of this contract.
- Custom HTML Mode is outside this schema.
- The generator does not accept or render v4 configurations yet. This document and JSON Schema define the target public contract.

The root object requires `schema_version`, `name`, `front`, and `back`. It may also contain `field_content`, `header`, `interaction`, `javascript`, and `local_config`. It does not contain `theme` or a manually maintained `fields` array. The generator infers Anki fields from references.

## 2. Field shapes

> **ELI5 —** A field is either one value, a list of values, or a table. We do not need a separate format switch to say that.

Each `field_content` entry declares one logical shape:

| Shape | Meaning | Text parser |
|---|---|---|
| `scalar` | One value or one complete document | No splitting |
| `list` | Ordered records | Splits records |
| `table` | Rows with named, typed columns | Splits rows and columns |

Anki field substitution is HTML-native. V4 does not distinguish plain text from HTML as separate storage formats and does not guess the format by inspecting angle brackets. Scalar and List values can contain Anki HTML. Table cells are text by default; the Relation pool's optional rich display column is a defined exception.

Defaults for the current text parser:

- List separator: `|`.
- Table row separator: newline followed by `|`.
- Table column separator: `~`.
- Table columns are named and typed as `text`, `boolean`, or `number`; omitted column type means `text`.
- A Table has at least one column. This permits one-column distractor pools.

Separators may be overridden in template configuration and, where allowed, through per-note CardConfig. A per-note override never changes the field's declared Shape.

The JSON Schema defines the syntax. Semantic validation must additionally reject duplicate column names, invalid typed values, incompatible references, and row/column separator conflicts.

## 3. Content nodes and roles

> **ELI5 —** One generic Content node displays different kinds of information. Role tells the theme what job that information has.

A displayed field uses `kind: "content"` with a `source` reference and an explicit `role`:

| Role | Meaning |
|---|---|
| `focus` | Main concept or subject |
| `prompt` | Question or stimulus |
| `recall` | Meaning or answer to remember |
| `hint` | Supporting memory cue |
| `context` | Example, explanation, or additional context |

The Anki field name does not determine Role. The optional `label` is only visible text; it does not change parsing or behavior. There is no separate Emphasis setting.

The optional `render` is normally omitted, meaning regular Anki HTML. Use `render: "anki_cloze"` when a List contains alternative native Cloze contexts.

## 4. Presentation

> **ELI5 —** Presentation decides what is visible and in what order. It does not change the data or the correctness rules.

For List content, `presentation.mode` supports:

- `all`: show every record;
- `limit`: show only the first `limit` records;
- `expand`: show `initial_visible` records and let the learner reveal the remainder;
- `step`: show one record at a time, with previous/next navigation.

The default mode is `expand`, with `initial_visible: 1`.

Ordering is separate from visibility. `order` accepts `original`, `random`, or a column sort object containing `by` and optional `direction` (`asc` or `desc`). A random subset and a random order are different operations.

For Table content, `show_columns` optionally selects the visible columns. It does not create a selectable-table interaction.

Random-one presentation is expressed with `select: "random_one"` and `restore_on: "back"` on Front. The matching Back content uses the same component `id` and `select: "restore"`. This guarantees that both sides refer to the same alternative.

## 5. Tasks

> **ELI5 —** A task is something the learner does. Different tasks keep their own answer model and evaluation rules.

V4 defines four task kinds:

### 5.1 Relation

> **ELI5 —** Relation connects records in a Source pool to records in a Target pool. The expected answer is a set of links between their IDs.

A Relation task references:

- `source_pool`: a Table with a unique text `id`, a text `short` display value, and an optional text `rich` display value;
- `target_pool`: the same Table structure;
- `expected_relations`: a Table with text columns `source_id` and `target_id`;
- optional source- or target-side distractor Tables, each a one-column text-ID pool.

The optional `rich` column contains trusted Anki HTML. Normal Table cells remain text and are not interpreted as HTML.

The expected answer is a set of pairs:

`(source_id, target_id)`

A source may link to multiple targets, and a target may be linked from multiple sources. This is the single Relation model; there is no separate Select or Categorize task type.

**Select is the one-source special case of Relation.** When `source_pool` contains exactly one record, the learner selects one or more related Target records for that single Source. When it contains multiple records, the same Relation contract presents a multi-question categorization task. Both produce the same kind of submitted relation set and use the same set-comparison evaluation.

The distinction comes from the source data cardinality, not from a separate task name or a Boolean `correct` column. Distractors add candidates to a pool but never create expected relations.

A Relation attempt stores the submitted pairs. Evaluation compares the submitted set with the expected set; missing and extra pairs remain distinguishable for feedback.

### 5.2 Reorder

> **ELI5 —** Reorder asks the learner to rearrange records. It is not the same as sorting the data automatically.

A Reorder task references a Table with:

- `position`: a finite Number column defining canonical order;
- `value`: a Text column shown to the learner.

Positions must be unique. The runtime may derive transient row IDs from source indexes; a user-authored ID column is not required. The attempt stores the submitted order, and evaluation compares it with canonical numeric order.

### 5.3 Answer

> **ELI5 —** Answer shows a prompt, accepts text, and checks it with a validator.

The initial contract supports:

- optional Prompt source, normally a List;
- `choose: "random_one"` when one prompt is selected from alternatives;
- text response;
- Regex evaluation using a pattern from a Scalar field.

The attempt stores the chosen prompt index and entered text. `task_result` on Back restores the same prompt and evaluation result.

### 5.4 Reveal

> **ELI5 —** Reveal opens a sequence of hints without grading an answer.

Reveal references a List field and supports:

- optional `placeholder` (default `?`);
- `behavior: "stop"` or `"cycle"`;
- `order: "original"` or `"random"`.

Reveal is not List Step. Step navigates between equivalent records; Reveal exposes progressively more help.

## 6. Task results and Front/Back pairing

> **ELI5 —** Front starts a task. Back refers to that same task by ID to show the result.

Tasks that produce an evaluated attempt have a stable `id`. A Back-side node uses:

```json
{
  "kind": "task_result",
  "for": "task-id"
}
```

The `for` value must reference exactly one task on Front. IDs are unique across the template. Task-specific state and evaluation remain explicit; the schema does not introduce a universal Activity Engine.

## 7. Anki Cloze

> **ELI5 —** Native Cloze is still handled by Anki. Randomized Cloze chooses one alternative before Anki renders it.

Native Cloze uses `kind: "anki_cloze"` and a Scalar field. The generator emits Anki's native Cloze filter; it does not implement Anki card generation.

Randomized Cloze is not a new task type. It is List content with `render: "anki_cloze"`, `select: "random_one"` on Front, and `select: "restore"` on Back. The selected alternative index must be persisted so Back renders the same wording.

## 8. CardConfig, header, and interaction

> **ELI5 —** Optional card-level settings stay outside the content model. They configure metadata, controls, or limited per-note overrides.

- `header` remains an optional metadata strip, with literal text or field references, placement, and optional style tokens.
- `interaction` keeps keyboard bindings, Anki User Action slots 1–8, and an opt-in diagnostics flag.
- `javascript` remains a path to user-authored JavaScript relative to the template file.
- `local_config.field` references the Anki field containing CardConfig JSON.

CardConfig remains a bounded override mechanism, not an arbitrary JSON patch. It may override declared parser separators and explicitly supported presentation/task settings. It cannot change a field's Shape or rewrite the task model. Invalid local overrides fall back to template defaults and should report diagnostics where available.

Themes are not part of this JSON contract. Visual appearance is selected by the CSS installed in Anki's Styling field.

## 9. Semantic validation requirements

> **ELI5 —** JSON Schema checks the shape of the configuration. The generator must also check that the pieces refer to each other correctly.

The JSON Schema cannot verify every cross-reference. The v4 validator must additionally enforce:

1. Every field reference resolves to a declared Anki field shape; every declared `field_content` entry is used.
2. A consumer receives the correct Shape: Content accepts a declared field shape; Reveal and Answer Prompt require List; Relation pools and relation pairs require Table; Reorder requires Table; native Cloze requires Scalar.
3. Table column names are unique. Table row values match the declared number of columns and their declared types.
4. Relation pools require `id:text` and `short:text`; `rich:text` is optional. Relation pairs require exactly `source_id:text` and `target_id:text`. Distractor pools contain one text ID column.
5. Relation source and target record IDs are unique within each pool. Every expected pair references an existing source and target. Duplicate expected pairs are rejected.
6. A one-record Relation source pool uses the Select presentation; multiple source records use the multi-question Relation presentation. The task name remains `relation` in both cases.
7. Relation attempts compare sets of pairs. No Boolean answer-key column or separate Select evaluator is used.
8. Reorder requires `position:number` and `value:text`, with unique finite positions.
9. Task IDs are unique. Every `task_result.for` points to one Front task; task results cannot point to content or another result. A Back result cannot be declared for a Front-only Reveal.
10. Randomized Cloze uses a matching ID on Front and Back; Front selects one alternative and Back restores it.
11. List/Table separators are non-empty, and Table row/column separators do not contain one another. Presentation options are valid only for their selected mode (`limit` only with `mode: "limit"`; `initial_visible` and `display_limit` only with `mode: "expand"`).
12. `name` is a safe single output-directory name; field references contain only valid Anki field names; `javascript`, when present, is a relative path.
13. `local_config.field` is separate from all referenced data fields.

## 10. Explicitly excluded from v4

> **ELI5 —** V4 does not carry every old feature forward. A cleaner model is allowed to remove obsolete structures.

- The legacy `collection` component and its selection modes are not part of v4.
- There is no standalone `select` task: Select is a single-source Relation.
- There is no standalone `categorize` task: multi-source categorization is Relation.
- There is no `type` component discriminator; card nodes use `kind`.
- There is no `format` property beside Shape.
- There is no per-note `theme` value.
- There is no top-level `fields` list.
- There is no generic Activity Engine, plugin framework, media manager, or note-data generator.

## 11. Implementation status

> **ELI5 —** The contract now exists as a JSON Schema and examples. The generator still needs to learn how to validate and render it.

The JSON Schema is at [`schemas/component-v4.schema.json`](../schemas/component-v4.schema.json). Canonical fixtures are in [`schemas/examples/`](../schemas/examples/). The v3 CLI path is unchanged in this change; v4 generation support is a subsequent implementation step.
