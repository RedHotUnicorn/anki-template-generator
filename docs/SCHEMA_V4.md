# Component Mode — Schema v4

> **ELI5 —** V4 describes a card through the shape of its data, the role of displayed content, and the task the learner performs. It is a new contract, not a compatibility layer for v3.

The normative machine-readable definition is [`schemas/component-v4.schema.json`](../schemas/component-v4.schema.json). The examples in [`examples/v4/`](../examples/v4/) are canonical fixtures for this contract.

## 1. Version boundary

> **ELI5 —** V3 and v4 are two different formats. V4 does not need to preserve old component names or old JSON structure.

- Component Mode v4 uses `schema_version: 4`.
- V3 remains a separately supported generation path; the CLI accepts both schema v3 and schema v4 configurations.
- V4 is intentionally breaking. No automatic v3-to-v4 migration is part of this contract.
- Custom HTML Mode is outside this schema.
- The CLI accepts schema v4 and generates template bundles. Component data parsing and task interaction remain in their standalone browser runtimes; Anki client rendering still requires focused manual verification.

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
- `expand`: show `initial_visible` records and let the learner reveal the remainder. Optional `display_limit` caps the total number of records available after expansion and must be at least `initial_visible`;
- `step`: show one record at a time, with previous/next navigation. Navigation stops at the first and last records rather than wrapping.

The default List mode is `expand`, with `initial_visible: 1`. The `limit` mode uses a separate required `limit` count; `display_limit` is the maximum total record count for `expand`.

Ordering is separate from visibility. List content accepts `original` or `random`. Table content additionally accepts a column sort object containing `by` and optional `direction` (`asc` or `desc`). Text columns sort case-insensitively, Boolean columns sort false before true, and Number columns use decimal ordering rather than floating-point rounding.

For Table content, `show_columns` optionally selects the visible columns in the requested order. A Table renders column headings derived from the column identifiers (for example, `source_id` becomes `Source ID`); cell values are rendered as text and are not interpreted as HTML. It does not create a selectable-table interaction.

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

The standalone v4 Relation renderer/runtime is implemented in `component_mode/relation_v4.py` and `assets/runtime/relation_v4.js`. It builds prompt/option pools from expected relation rows, resolves optional distractor IDs through the corresponding pool, supports both directions, saves canonical Source/Target pairs for Back, and reports matched, missing, and extra links. A one-row Source pool naturally produces the Select view; multiple Source rows produce a question-by-question Relation view. Its semantic actions are `relation.option_previous`, `relation.option_next`, `relation.question_previous`, `relation.question_next`, `relation.answer_toggle`, and `relation.overview_toggle`. Option-focus actions move through candidate options on Front and result cards on Back; question and Overview actions are Front-only. These names can be bound through `interaction.keyboard` or `interaction.user_actions`. Component-level Python and Node tests cover the renderer, data contract, attempt lifecycle, focus navigation, and action registration. Editorial v4 styling is registered through the theme manifest, and the renderer is integrated into the v4 CLI generation path.

### 5.2 Reorder

> **ELI5 —** Reorder asks the learner to rearrange records. It is not the same as sorting the data automatically.

A Reorder task references a Table with:

- `position`: a finite Number column defining canonical order;
- `value`: a Text column shown to the learner.

Positions must be unique. The runtime may derive transient row IDs from source indexes; a user-authored ID column is not required. The attempt stores the submitted order, and evaluation compares it with canonical numeric order.

The standalone v4 renderer/runtime is implemented in `component_mode/reorder_v4.py` and `assets/runtime/reorder_v4.js`. It parses the declared Table, derives transient row IDs from source rows, shuffles the learner-facing order, and stores the submitted order as an ordered ID array. Numeric position values define only the canonical answer; they are not shown on Front. Focus navigation and row movement are separate. The semantic actions are `reorder.item_focus_previous`, `reorder.item_focus_next`, `reorder.item_move_up`, and `reorder.item_move_down`; the sample template binds User Actions 2/3 to focus and 4/5 to movement. Back restores the same attempt and evaluates each position. The runtime shares only low-level Table parsing and guarded attempt persistence with other modules; it does not reuse the v3 Sequence task model or a generic Activity engine. Editorial Reorder styling is registered through the theme manifest, and v4 CLI generation is integrated.

### 5.3 Answer

> **ELI5 —** Answer shows a prompt, accepts text, and checks it with a validator.

The initial contract supports:

- optional Prompt source, normally a List;
- `choose: "random_one"` when one prompt is selected from alternatives;
- text response with an optional in-field `placeholder`;
- optional visible response caption through `response.show_label` (default `false`) and `response.label`;
- Regex evaluation using a pattern from a Scalar field.

The attempt stores the chosen prompt index and entered text. `task_result` on Back restores the same prompt and evaluation result.

The standalone renderer and runtime are implemented in `component_mode/answer_v4.py` and `assets/runtime/answer_v4.js`. The Front renderer carries the raw Prompt List and a text-filtered Scalar regex source; the runtime selects one prompt, accepts text, and stores the selected index and answer under the Anki Card ID and task ID. The context signature includes the task configuration and raw prompt/pattern values, so changed note data cannot silently reuse an old attempt. Back restores the attempt and reports `correct`, `incorrect`, `unanswered`, or `invalid_pattern`. Regex literals support the `i`, `m`, `s`, and `u` flags; a match must cover the entire submitted string. The task has its own evaluator and state contract and does not reuse Relation or Reorder behavior. Its Editorial CSS is registered through the v4 theme manifest, and Answer generation is integrated into the v4 CLI path.

### 5.4 Reveal

> **ELI5 —** Reveal opens one hint at a time. It does not ask for an answer or grade anything.

Reveal references a List field and supports:

- optional `placeholder` (default `?`) shown before the first reveal;
- `behavior: "stop"` (the button disables on the last hint) or `"cycle"` (Next returns to the first hint after the last);
- `order: "original"` or `"random"`, applied before the first hint is shown.

The v4 List parser is used, so escaped separators and authored Anki HTML are retained. An empty List hides the Reveal control. Reveal has no `task_result`, does not grade an answer, and does not create persisted attempt state. Previous navigation, when bound, moves back through already revealed hints and stops at the first one.

The standalone renderer/runtime are implemented in `component_mode/reveal_v4.py` and `assets/runtime/reveal_v4.js`. The available per-task actions are `reveal.<task-id>.next` and `reveal.<task-id>.previous`; they can be bound through `interaction.keyboard` or `interaction.user_actions`. Its Editorial stylesheet is registered through the v4 theme manifest, and Reveal generation is integrated into the v4 CLI path.

Reveal is not List Step. Step navigates between equivalent records; Reveal progressively discloses hints.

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

> **ELI5 —** Native Cloze delegates deletion and card creation to Anki. Randomized Cloze first lets Anki process the cloze markup, then chooses one of the alternative contexts and remembers that choice for Back.

Native Cloze uses `kind: "anki_cloze"` and a Scalar field. The generator emits Anki's native `{{cloze:Field}}` filter; it does not parse or implement cloze markers. The note type must be a Cloze note type.

Randomized Cloze is not a new task type. It is List content with `render: "anki_cloze"`, `select: "random_one"` on Front, and `select: "restore"` on Back. The selected alternative index is persisted using the Anki Card ID and stable Content ID so Back renders the same wording.

The rendering order is deliberate:

1. Anki applies `{{cloze:Field}}` to the complete List field.
2. The v4 List parser splits both the original field and Anki-filtered HTML into corresponding alternatives.
3. Front randomly selects one alternative and stores its index; Back restores that index from the saved attempt.
4. The selected Anki-filtered HTML is displayed. The generator does not reimplement Anki's cloze deletion renderer.

**Constraint:** every alternative in a Randomized Cloze List must contain native Cloze markers and use the same set of cloze ordinals (for example, all alternatives use `c1`). This keeps Anki's generated cloze-card set consistent across alternatives. A note with mismatched ordinals is rejected at runtime with a diagnostic rather than silently creating alternatives that belong to different cards.

Randomized Cloze uses the shared guarded attempt persistence primitives, but it is a Presentation selection pattern, not an Answer/Relation/Reorder task. It has no `task_result` and no grading step.

## 8. CardConfig, header, and interaction

> **ELI5 —** Optional card-level settings stay outside the content model. They configure metadata, controls, or limited per-note overrides.

- `header` remains an optional metadata strip, with literal text or field references, placement, and optional style tokens.
- `interaction` keeps keyboard bindings, Anki User Action slots 1–8, and an opt-in diagnostics flag. Global actions include `audio.replay`, `diagnostics.toggle`, card-section navigation, active-list navigation, and viewport scrolling. Relation, Reorder, and Reveal register task-specific actions; the complete inventory is in [Interaction Action Audit](INTERACTION_ACTION_AUDIT.md).
- `javascript` remains a path to user-authored JavaScript relative to the template file.
- `local_config.field` references the Anki field containing CardConfig JSON.

CardConfig remains a bounded override mechanism, not an arbitrary JSON patch. The current v4 resolver accepts two optional root objects: `fields` and `components`.

- `fields` is keyed by exact Anki field name. A List field accepts only `separator`; a Table field accepts only `row_separator` and `column_separator`. Scalar fields do not accept parser overrides.
- A per-field override is applied atomically. Invalid values, unsupported keys, or overlapping Table separators discard that field's complete override and retain its template descriptor. A valid override for another field is unaffected.
- Invalid JSON or a non-object JSON root discards the whole CardConfig and retains all template defaults. Unknown fields and unknown root keys are ignored with warnings.
- A non-empty `components` object is currently ignored with a warning. Component-specific overrides are not part of the v4 contract yet; old v3 options such as `show_label`, `font_size`, Collection selection, and Collection ordering are not carried forward.
- CardConfig cannot change a field's Shape, Table columns, or task model. It is parsed before the Shape parser runs.

Themes are not part of this JSON contract. Visual appearance is selected by the CSS installed in Anki's Styling field.

## 9. Semantic and field-data validation

> **ELI5 —** JSON Schema checks the JSON structure. The v4 semantic validator checks whether fields, Shapes, tasks, and Front/Back references fit together. Actual note values can only be checked after Anki supplies them.

### 9.1 Configuration-time validation

The standard-library validator in `src/anki_template_generator/config/component_v4.py` complements the JSON Schema. Run it after JSON Schema validation. It checks facts available from the template configuration:

1. Every field reference resolves to a declared Anki field Shape; every declared `field_content` entry is used. This includes field references in the optional header.
2. Consumer/Shape compatibility: Content may display any declared Shape; Reveal and Answer Prompt require List; Relation pools and relation pairs require Table; Reorder requires Table; native Anki Cloze requires Scalar; Content rendered as Anki Cloze requires List; Answer Regex source requires Scalar.
3. Table column identifiers are valid and unique, column types are supported, and row/column separators are non-empty and do not contain one another.
4. Relation pool descriptors contain `id:text` and `short:text`; optional `rich` must be text. Expected-relation descriptors contain exactly `source_id:text` and `target_id:text`. A distractor descriptor contains exactly one `id:text` column.
5. Reorder descriptors contain `position:number` and `value:text`.
6. Presentation options match their Shape and mode. `show_columns` and column-sort `order.by` references must exist in the source Table.
7. Task IDs are unique; tasks appear on Front; task results appear on Back and refer to a Front task. Reveal cannot have a task result.
8. Randomized content has one Front `random_one` selector and one Back `restore` node with the same ID, source field, and render mode.
9. `local_config.field` is separate from all referenced data fields. `name` is a safe single output-directory name; `javascript`, when present, is relative to the template file.

This validator uses no third-party dependency. The v4 CLI invokes it after JSON Schema validation; the v3 generation path remains separate.

### 9.2 Note-data parsing and validation

> **ELI5 —** The configuration validator cannot inspect field values stored in individual Anki notes. The Shape parser receives the actual field text and converts it into usable Python values.

The standalone parser API is implemented in `src/anki_template_generator/parsing.py`:

- `parse_field_value` dispatches by Shape. Scalar remains the exact original string; List becomes a list of HTML-capable strings; Table becomes row dictionaries keyed by column name.
- List splitting respects backslash escapes, quoted HTML attributes, comments, and open-tag continuation at record boundaries. It follows the existing repeatable-list scanner behavior.
- Table splitting follows the v4 row/column delimiter grammar. It normalizes CRLF/CR, skips empty rows, trims cell boundaries, and does not interpret HTML. Boolean cells become Python booleans; finite Number cells become exact `Decimal` values.
- Every non-empty Table row must contain exactly the declared number of cells. Invalid Boolean/Number values and malformed descriptors return structured `ShapeDataError` diagnostics.
- `validate_relation_data` enforces non-empty unique Source/Target IDs, non-empty short display values, resolvable expected-pair IDs, and no duplicate expected pairs.
- `validate_reorder_data` enforces text values and finite unique numeric positions, returning rows in canonical numeric order.

The normalized data contract is implemented in `src/anki_template_generator/field_data.py`. `normalize_card_fields` resolves CardConfig before parsing, then returns an immutable field-name mapping of `NormalizedScalar`, `NormalizedList`, and `NormalizedTable` values. Table column metadata and typed rows are retained; List records remain HTML-capable strings. Missing Anki field values are treated as empty fields. If one field cannot be parsed, its diagnostics are retained and other successfully parsed fields remain available.

The resolver and normalized data model are unit-tested but are not yet wired into CLI generation.

### 9.3 Generic Content rendering and Presentation runtime

> **ELI5 —** The renderer builds the card's HTML structure, then a small browser runtime fills List and Table sections after Anki has substituted the note fields.

The component-level renderer is implemented in `src/anki_template_generator/component_mode/content_v4.py`. `render_content_node` accepts a validated Content node and its declared `field_content` descriptor, then emits Anki template markup. Scalar values are inserted directly as Anki HTML. List and Table fields are carried in an inert `<template>` element so their raw field value is available to the browser runtime without showing the source text.

The standalone runtime is `src/anki_template_generator/assets/runtime/content_v4.js`; `load_component_v4_content_runtime()` loads it after the shared Table tokenizer. It does not alter the v3 runtime bundle.

- List records retain Anki HTML. The runtime supports `all`, `limit`, `expand`, and `step`; `expand` toggles Show more/Show less, while `step` provides Previous/Next controls and a position counter.
- Table rows are parsed against their declared column types. Table cells are output as text, not HTML. `show_columns` controls visible columns; `order` can preserve, randomize, or sort by a typed column.
- Empty parsed List/Table sources are hidden. A malformed Table is not partially rendered; the runtime clears its output and reports a warning/diagnostic.
- This generic path supports `render: "anki_html"`. Native Cloze is emitted through Anki's native cloze filter; Randomized Cloze has a separate runtime for alternative selection and Back restoration.

The Content renderer and browser runtime are integrated into v4 template generation and the CLI. Anki substitutes note fields at review time, then the browser runtime parses and presents List/Table values. This path does not generate or transform note data.

Select-versus-multi-question Relation presentation remains data-driven: the implemented Relation runtime chooses the one-source Select UI or the multi-source Relation UI from the number of parsed Source records. No separate task setting or config-time cardinality flag is introduced.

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

> **ELI5 —** The v4 contract is connected to the CLI. The generator combines validation, node rendering, required browser runtimes, theme CSS, and the install bundle.

The JSON Schema is at [`schemas/component-v4.schema.json`](../schemas/component-v4.schema.json), and canonical fixtures are in [`examples/v4/`](../examples/v4/). The standalone implementation now covers Shape parsing and normalized field data, bounded CardConfig resolution, generic Content and Presentation, Relation, Reorder, Answer/Regex, Reveal, Native Cloze, and Randomized Cloze. The corresponding renderers/adapters and browser runtimes have focused Python/Node coverage.

The manifest-backed v4 Theme API in `anki_template_generator.themes` discovers packaged themes and assembles card-scoped CSS. Editorial and Aubade are registered themes; each manifest provides shared base/Night Mode styles and dedicated Content, Relation, Reorder, Answer, Reveal, Native Cloze, and Randomized Cloze feature styles. Native and Randomized Cloze share one stylesheet per theme, which is deduplicated during assembly. Theme identity is intentionally not part of this JSON contract or CardConfig.

The v4 generator is implemented in `component_mode/generator_v4.py` and is selected by the CLI when `schema_version: 4` is present. It validates the configuration, renders Front and Back independently, includes shared runtime dependencies once in dependency order, assembles scoped CSS from the selected theme manifest (Editorial by default), and writes the standard template bundle. The existing schema-v3 generator and Custom HTML Mode remain separate paths.

The `note-fields.json` files in `examples/v4/` are sample Anki field values for parser/runtime fixtures, not template configs or input to template generation. `generate-all` intentionally skips those sidecars. The generator does not read or package note data, create notes, or build decks.

The Python Normalized Field Data API remains a separate data-processing interface; template generation does not require note values because Anki substitutes them at review time. Anki Desktop/AnkiMobile rendering and interaction checks remain an owner-led follow-up.
