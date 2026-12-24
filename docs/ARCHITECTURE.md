# Architecture

This document describes the implementation currently present in the repository.

## Package and entry points

The Python implementation is the `anki_template_generator` package under `src/anki_template_generator/`. Setuptools discovers packages from `src/`; the installed `anki-template-generator` console command calls `anki_template_generator.cli:main`. The package requires Python 3.11 or newer and declares no runtime dependencies.

The root `generator.py` is a source-checkout and legacy-import compatibility wrapper. When run from a checkout, it adds that checkout's `src/` directory to `sys.path`, delegates command handling to the package CLI, and re-exports names used by existing direct imports. It does not contain a second implementation. The installed command imports the installed package and does not rely on the repository or current working directory.

## Module responsibilities

- `cli.py` parses `generate` and `generate-all`, dispatches Component Mode or Custom HTML Mode, reports per-file results, and optionally writes a batch-level `combined.css` from successful outputs (enabled by default).
- `config/common.py`, `config/component.py`, and `config/custom_html.py` validate and normalize common values and mode-specific configuration. The Component Mode validator uses the registry for component types and options.
- `components/registry.py` defines the static `COMPONENT_REGISTRY`. Each `ComponentDefinition` records its identifier, whether it is repeatable, allowed options, default `item_style`, and HTML renderer. The derived type/renderer collections are compatibility views of this registry, not independent sources of component metadata.
- `components/term.py`, `components/repeatable.py`, `components/rich_content.py`, `components/hint.py`, `components/cloze.py`, `components/regex_input.py`, and `components/sequence.py` render component markup. `components/rendering.py` selects a registered renderer and builds Header markup. Renderers do not import the CLI or validators.
- `component_mode/generator.py` orchestrates schema v3 Component Mode and remains unchanged for existing configurations. `component_mode/generator_v4.py` orchestrates v4 validation, node rendering, dependency-aware runtime assembly, theme CSS, and template packaging.
- `custom_html/validation.py` checks user-authored Anki template syntax. `custom_html/resources.py` reads resources declared by the user, and `custom_html/generator.py` validates, embeds applicable scripts, and packages Custom HTML output.
- `rendering/html.py`, `rendering/scripts.py`, and `rendering/source_config.py` provide shared HTML helpers, inline JavaScript insertion, embedded source preservation, and generated-code annotations.
- `runtime/resources.py` loads the package's CSS/JS assets; `runtime/bundle.py` assembles JavaScript sources in their declared order.
- `assets/runtime/activity.js` contains the Activity parser, Direction Model, and Selection Engine (`all`, `random`, `balanced`, group minimums, and independent item/group shuffling). Activity and Sequence share low-level delimiter scanning through `table_tokenizer.js`; their row interpretation, validation, diagnostics, and output models remain separate. `activity_state.js` owns Categorize's many-to-many answer schema, domain validation, answer updates, and evaluation. Shared attempt identity and guarded JSON persistence are implemented once in `attempt_persistence.js`; `activity_state.js` adapts those primitives to its own state validator and Front/Back lifecycle. `activity_ui.js` implements Categorize question navigation, answer toggling, Overview, and Back results. The shared persistence and tokenizer runtimes plus Categorize modules are conditionally bundled for the paired `categorize` / `categorize_reveal` components; Node-backed tests live in `test_activity_runtime.py`, `test_activity_state.py`, `test_activity_ui.py`, and `test_table_tokenizer.py`.
- `assets/runtime/sequence.js` parses the typed Sequence table and sorts canonical rows numerically; low-level splitting delegates to `table_tokenizer.js`. `sequence_state.js` keeps its separate ordered-ID schema, validates selections and moves, and evaluates each submitted position; it delegates identity, storage-key, and guarded JSON persistence mechanics to `attempt_persistence.js`. `sequence_ui.js` implements row selection, dedicated-handle drag reordering, semantic focus/move actions, and Back results. The shared persistence/tokenizer runtimes and Sequence modules are conditionally bundled for the paired `sequence` / `sequence_reveal` components; Node-backed tests live in `test_sequence_runtime.py`, `test_sequence_state.py`, `test_sequence_ui.py`, and `test_table_tokenizer.py`.
- `packaging.py` writes the final files without owning template semantics.

The static Component Registry keeps validation metadata and render dispatch aligned. The dependency direction is from orchestration to validation/rendering/runtime/writing; component validation reads registry metadata, while registered renderers have no dependency on validation.

```mermaid
flowchart TD
    CLI[cli.py] --> CM[component_mode/generator.py]
    CLI --> CHG[custom_html/generator.py]
    CM --> CC[config/component.py]
    CC --> REG[components/registry.py]
    REG --> RENDERERS[components/term.py, repeatable.py, rich_content.py, and hint.py]
    CM --> CR[components/rendering.py]
    CR --> REG
    CM --> RT[runtime/bundle.py and resources.py]
    CHG --> CCH[config/custom_html.py]
    CCH --> CHR[custom_html/resources.py]
    CHG --> CHV[custom_html/validation.py]
    CM --> SCRIPT[rendering/scripts.py]
    CHG --> SCRIPT
    SCRIPT --> RT
    CM --> WRITE[packaging.py]
    CHG --> WRITE
    RT --> ASSETS[package CSS and JS assets]
```

## Component Mode and Custom HTML Mode

Component Mode requires `schema_version: 3` and accepts `term`, `hint`, `cloze`, `regex_input`, `answer_reveal`, `categorize`, `categorize_reveal`, `sequence`, `sequence_reveal`, `definition_list`, `example_list`, `mnemonic`, and `rich_content`. The `front` and `back` arrays are independent compositions: each side renders only its own configured components, in array order. The generator does not insert `FrontSide` or copy Front components to Back. A Term needed on Back must be explicitly listed there. It infers fields from component and metadata references and rejects a separate `fields` array. The Editorial theme is the only supported Component Mode theme. Header remains a separate page-level feature; `header.show_on` selects Front and/or Back independently.

The non-repeatable `term` component accepts `font_size`: `small`, `medium`, `large`, or `xlarge`. It defaults to `large`; the Term heading uses regular font weight. The legacy `appearance: "compact"` option remains supported and maps to `medium` unless `font_size` is explicitly supplied. Term and other label-capable components accept `show_label` (default `false`) and optional `label` text. This applies to Term, Definition List, Example List, Mnemonic, Collection, and Rich Content. Definition List, Example List, Mnemonic, and Rich Content also accept `show_field_name` (default `false`) to expose the underlying Anki field name as secondary heading metadata. For these informational sections, an explicitly empty `label` produces no display title; when `label` is omitted, the existing humanized field-title fallback remains. A generated fallback is not repeated as a field-name annotation. Collection retains its field-title fallback. Label visibility is component-specific and requires no JavaScript.

The non-repeatable `cloze` component emits Anki's native `{{cloze:Field}}` filter and therefore requires an Anki Cloze note type. The generator does not parse or implement cloze markers.

The repeatable `collection` component renders a typed, multi-column table stored as hand-editable text in one Anki field. Declare `field_content.<Field>` with `format: "delimited"`, `shape: "table"`, `row_separator` (defaults to `"\\n|"`), `column_separator` (defaults to `"~"`), and a `columns` array. Each column has a unique simple `name` and `type` of `text`, `boolean`, or `number`. A row is written as `| value ~ value`; backslash escapes a configured delimiter or another backslash. Each collection instance requires a stable `id`; the same id on Front and Back must reference the same field and selection configuration.

Collection selection is independent of presentation. `selection.mode` supports `all`, `random`, `balanced`, and `all_correct`; modes other than `all` require a positive `count`. `balanced` requires exactly one boolean column and aims for an even true/false split, filling any shortage from the other group. `all_correct` includes every true row and fills remaining slots from false rows; if true rows exceed the requested count, all true rows are retained and a warning is recorded. `order` accepts `random`, `original`, or `{ "by": "columnName", "direction": "asc" }`; numeric columns sort numerically. For subset-selection modes, Front saves the selected original row indexes in guarded `localStorage`; Back restores the same selection and can apply a different display order or visible-column set. `all` selects every valid row and does not need persisted selection state. If state storage is unavailable or the source data has changed, a deterministic fallback is used and a diagnostic is reported. Malformed rows are skipped individually; valid rows continue to render. Collection warnings/errors are sent to the diagnostics collector when it is available, otherwise they fall back to `console.warn`.

Component Mode can opt in to per-note overrides with `local_config: { "field": "CardConfig" }`. The referenced Anki field is included in the inferred field list and rendered as a hidden text-only carrier on Front and Back. Its value is JSON with two optional objects: `fields`, keyed by Anki field name, and `components`, keyed by stable component ID. The `fields` object supports delimiter overrides: `separator` for repeatable lists (including Regex Input question lists), `row_separator` / `column_separator` for collections, `show_label` for label-capable components, and `font_size` for Term (`small`, `medium`, `large`, or `xlarge`). The `components` object supports behavior overrides without changing the template structure: Collection accepts a partial `selection` override (`all`, `random`, `balanced`, or `all_correct`, with `count` where required) and side-specific `front.order` / `back.order` values (`random`, `original`, or a column sort object); Categorize Activity accepts a partial `selection` override (`all`, `random`, or `balanced`, with `count`, `min_per_group`, `shuffle_items`, and `shuffle_groups`). The same component ID's selection override applies to its Front/Back pair, so Collection restores the same selected rows on Back; order can still differ by side. Unspecified selection options inherit template defaults. Empty CardConfig restores template defaults. Invalid JSON, unsupported options, or invalid values are ignored and reported to Diagnostics where available. CardConfig is plain JSON text, not HTML; HTML-sensitive characters in JSON string values should use JSON Unicode escapes (for example `\\u0026` for `&`) to survive HTML textarea parsing. The repeatable runtime is included when local_config is enabled, including when it is needed only to apply Activity overrides.

The repeatable `definition_list`, `example_list`, and `mnemonic` components split a `delimited` list field by its configured separator and render each item as Anki HTML. Plain text remains valid without markup; formatting and HTML media can be authored in the same field. This content is trusted user-authored HTML and is not sanitized by the generator. `item_mode` is not part of schema v3. `hint` remains a separate plain-text component using Anki’s `text:` field filter. Progressive Hint levels preserve field order by default; set `order: "random"` explicitly to shuffle them. `collection` remains a typed table parser and renders cell values as text.

### `field_content` capability matrix

`field_content` is an explicit format contract for fields that a Component Mode consumer parses or renders in a specific way. It is not a generic annotation for every Anki field. The supported consumers are:

| Consumer / field role | Descriptor |
| --- | --- |
| `term.field` | Optional `anki_html` / `single` |
| `rich_content.field` | Optional `anki_html` / `document` |
| `definition_list`, `example_list`, `mnemonic` fields | Required `delimited` / `list` with `separator` |
| `hint.field` | Required `delimited` / `list` with `separator` |
| `regex_input.questions_field` | Required `delimited` / `list` with `separator`; question items are rendered as Anki HTML |
| `collection.field` | Required `delimited` / `table` with column definitions and row/column separators |
| `sequence.field` | Required `delimited` / `table` with position/value columns |
| `header.items[].field` | Optional `anki_html` / `single` |

`cloze.field`, `regex_input.field` (the regex pattern), and Categorize's `facts_field`, `dimension_field`, and `distractors_field` do not consume `field_content`; their parsing or display rules are defined by Anki or by the corresponding Activity contract. A descriptor attached only to one of these fields is rejected. When one field is shared by multiple consumers, its descriptor must satisfy each consumer's requirements.

The repeatable list renderer emits `item_style` as the CSS modifier suffix `anki-field-list__item--<value>`. The built-in styles are `definition`, `example`, `mnemonic`, `callout`, and the Collection-specific `collection` style. Other valid class tokens are an extension hook: add the corresponding CSS rule to the note type's Styling field. They do not create a new component or runtime behavior.

The non-repeatable `regex_input` component renders a single text input; there is no submit button or Front-side result. It reads a JavaScript regular expression from its referenced Anki field and accepts a raw pattern or `/pattern/flags`; supported flags are `i`, `m`, `s`, and `u`. Matching requires the entire entered string to match. An optional `placeholder` provides a short in-field cue; no placeholder or visible caption is added by default. The optional `show_label` setting reveals the answer caption, and `label` customizes its text. An optional `questions_field` references a delimited list in `field_content`; one question is randomly selected on Front and shown above the input. Its `Question` caption is hidden unless `show_label` is enabled. A stable `id` links the component to `answer_reveal` on Back, which restores the same HTML question; its caption is also opt-in through `show_label`, with optional `label` text. The selected question index and typed input are saved automatically through guarded `localStorage` access. If storage is unavailable, the first question is selected; answer feedback cannot be preserved. The field-list and Regex Input runtimes are included only on sides that need them.

The non-repeatable `answer_reveal` component is Back-only. Its `for` option references the `id` of a Regex Input on Front. It restores the same question and checks the silently saved input against the linked Regex Input pattern, then marks the single Term component on Back with a colored underline: green for a match, orange for a non-match or empty answer, and muted gray when the regular expression is invalid. No status text is displayed. The current implementation supports one connected Regex Input / Answer Reveal pair per template; when Answer Reveal is used, Front must contain exactly one Regex Input and Back exactly one Term component. The correct answer is shown by that Back-side Term, optionally with `appearance: "compact"`.

The non-repeatable `categorize` component is Front-only and is paired with exactly one Back-side `categorize_reveal` component through `for`. It references `facts_field` plus optional Source/Target `dimension_field` and `distractors_field` names; all referenced fields are inferred for `INSTALL.txt`. Its `direction` is `source_to_target` or `target_to_source`; `selection` uses the Activity Selection Engine's `all`, `random`, and `balanced` modes with optional `min_per_group` and independent item/group shuffle flags. The pair is available in Component Mode schema v3 and does not change Collection, Regex Input, or existing component configuration.

Categorize uses a question-and-pool interaction. One question is active; the full answer pool remains visible, and each choice toggles a many-to-many association without leaving the pool. The touchscreen uses tap targets; Anki User Actions move answer focus up/down and move between questions left/right. The Overview preserves the current question and focus; tapping an Overview row opens that question for editing. On Back, `categorize_reveal` restores the attempt and shows per-question status, selected answers, correct answers, omissions, and extras. Slots 2/3 are deliberately view-aware: on Front they move focus through answer choices; on Back they move focus through result cards, with the green marker following the active result. Slots 4/5 move between Front questions; slot 7 toggles the focused Front answer; slot 8 switches Overview/editing; slot 6 remains diagnostics. Anki's A button remains Show Answer.

Activity table cells are plain text in v1. The runtime injects only its Activity parser, attempt state, and Categorize UI when this pair is configured; `activity.css` is similarly conditional. The attempt identity is derived from the generated card-template scope, card type, and stable Activity context signature because an Anki template does not expose a portable native Card ID. This is stable across the Front/Back pair and each Front starts a fresh attempt, but identical note content in the same card template shares the same storage key; simultaneous duplicate-card rendering is not supported. Client behavior still requires manual Anki QA.

Sequence is a separate Activity type, not a Categorize setting or a Collection mode. The `sequence` / `sequence_reveal` pair consumes a typed delimited table with a numeric position and text value. Position values must be finite and unique; canonical order is numeric ascending, while Front shuffles the source-row IDs and hides the position values. Tapping a row's text selects it; a dedicated handle reorders it through Pointer Events, leaving the rest of the row available for normal page scrolling. The semantic actions `sequence.item_focus_previous`, `sequence.item_focus_next`, `sequence.item_move_up`, and `sequence.item_move_down` keep focus changes separate from item movement and can be bound to keyboard keys or User Action slots. Focus actions are view-aware: on Front they select a row; on Back the same actions move focus through result rows and scroll the active result into view, including above AnkiMobile's native answer bar. Move-up/down actions remain Front-only. Each reorder is saved in Sequence-specific ordered-ID attempt state; Back restores the exact submitted order and compares item IDs position-by-position with the canonical order. Sequence has its own parser, state/evaluator, UI, and conditional CSS rather than reusing Categorize's group/answer map. The initial version uses all rows and plain-text labels; rich item HTML, audio, CardConfig overrides, and Anki grading are outside its scope. The owner has recorded focused manual checks of Sequence on Desktop and AnkiMobile, including Front/Back behavior, order restoration, drag cancellation, User Actions, Night Mode, and narrow-screen appearance; a complete client/version matrix is not claimed. A general context-sensitive User Action router remains future work; Categorize retains its own view-aware actions.

`rich_content` is a non-repeatable whole-field renderer. Its configuration requires `type` and `field`, and accepts optional `label`, which defaults to a readable form of the field name:

```json
{"type": "rich_content", "field": "Explanation", "label": "Explanation"}
```

The renderer wraps the direct Anki substitution `{{Explanation}}` in a field guard, so Anki hides the component for an empty field. The inserted field value is not parsed or escaped by Python. Anki handles its own field and media processing; the generator does not recognize image, audio, or other content formats and does not manage media files. The component adds no JavaScript and is not repeatable.

Custom HTML Mode accepts user-authored Front, Back, CSS, and optional JavaScript. It checks declared fields, known Anki template constructs, conditional blocks, and `FrontSide`; unfamiliar syntax can be reported as a warning because this validator is not Anki's template engine. Custom HTML can opt into the shared repeatable renderer with `data-anki-list`; the shared renderer now treats list items as HTML and no longer exposes a text/HTML mode. The optional `fields[].content_hint` value is validated as `text`, `audio_markup`, `image_markup`, or `html`, but is informational metadata only: it does not change field validation, template rendering, or the install guide. The original value remains in the preserved source configuration.


## Editorial design tokens

The Editorial theme defines semantic color, typography, spacing, radius, and control tokens on the generated card root. All token declarations remain inside the existing card-scope placeholder, so independently generated card templates can coexist in one shared Anki Styling field. Light and Night Mode palettes are defined centrally; component styles consume those tokens while retaining component-specific layout and behavior. Night Mode overrides both supported host classes (`.nightMode` and `.night_mode`) at the scoped card root rather than repeating per-component color rules. The first token migration covers the core content and header styles, repeatable lists and Collection, Hint, Regex Input, Categorize, Sequence, and Rich Content. Sequence's primary row text uses the shared larger body size.

The Lexicographic Entry composition is maintained as five ordered source modules: `lexicographic-shell.css`, `lexicographic-sections.css`, `lexicographic-controls.css`, `lexicographic-content.css`, and `lexicographic-responsive.css`. `runtime/resources.py` concatenates them after the shared Editorial assets in that explicit order. They are source-organization boundaries, not independent CSS layers or runtime modules: generated Anki Styling still contains one ordinary stylesheet, with the same cascade and card-scope replacement. Keep vocabulary-specific heading, control, and reading-composition selectors in these Lexicographic modules; put only patterns proven reusable across card families into the shared Editorial files.

## Component Mode CSS isolation

Each generated Component Mode card root carries a deterministic `atg-scope-<hash>` class derived from the normalized configuration content. Front and Back from the same configuration share that class; a different configuration receives a different class, even when its `name` is identical. The scope is present on the `.anki-component-card` root, and all packaged Editorial, Hint, and Regex Input CSS selectors are prefixed with that root selector. This includes responsive and Night Mode rules. The generator resolves a source CSS placeholder during generation; the emitted `styling.css` contains ordinary CSS and no runtime CSS parser is needed.

Anki has one shared Styling field per note type, not one per Card Type. Multiple generated Component Mode card templates can therefore coexist under one note type: concatenate their complete `styling.css` files in the shared Styling field and keep each card type's own Front and Back templates. The generated `INSTALL.txt` repeats this instruction. Replacing the shared Styling field with only the newest bundle would remove the other card templates' styles. Different note types continue to have separate Styling fields.

Custom HTML Mode is intentionally unchanged. Its HTML and CSS are user-authored, so the generator preserves them verbatim rather than rewriting selectors; authors who share a note type across several Custom HTML card templates should namespace their own CSS selectors.

## Generated HTML source and annotations

Every generated `front.html` contains the exact UTF-8 source text of the `template.json` used for generation. The source is stored in one inert HTML `<template id="atg-source-config">` element at the top of Front HTML; it is not duplicated into Back HTML and is not visible as card content.

The element carries `data-format`, `data-source-file`, `data-generator-version`, `data-schema-version`, and `data-source-sha256` attributes. The SHA-256 digest is calculated from the original source-file bytes. HTML character references protect source values such as `{{Anki}}`, `</template>`, and markup-like strings from Anki's template parser and the HTML parser while retaining the original text.

To recover the original JSON from a rendered DOM, read:

```javascript
const sourceElement = document.getElementById("atg-source-config");
const originalTemplateJson = sourceElement.content.textContent;
```

The embedded text can be written back to `template.json` without reformatting or reserializing it. The generator also places readable `ATG` comments around the generated Front/Back sections, each Component Mode component, metadata headers, and embedded JavaScript runtime sections. Custom HTML markup is preserved as authored; the generator adds metadata and explanatory comments around it rather than reformatting user-owned HTML.

The embedded JSON preserves the configuration file itself, not files referenced by it. Custom HTML templates, stylesheets, and user JavaScript remain external resources referenced by relative paths in the source configuration.

## Package assets and user resources

The package-owned assets are stored under `src/anki_template_generator/assets/`:

- `themes/editorial/` contains the existing v3 Editorial CSS assets, five ordered Lexicographic Entry source modules, and standalone v4 Answer/Reveal reference styles. `themes/<theme-id>/theme.json` is the manifest entry point for the separate v4 theme loader; the v3 generator continues using its existing Editorial path.
- `runtime/` contains legacy v3 assets and the v4-specific `content_v4.js`, `relation_v4.js`, `reorder_v4.js`, `answer_v4.js`, `reveal_v4.js`, and `randomized_cloze_v4.js` modules. `runtime/bundle_v4.py` assembles v4 scripts with shared `bootstrap.js`, `interactions.js`, `table_tokenizer.js`, and `attempt_persistence.js` dependencies only when required, emitting every dependency once before task modules. V3 continues to use its original `runtime/bundle.py` assembly.

Setuptools explicitly includes `assets/themes/*/*.css`, `assets/themes/*/*.json`, and `assets/runtime/*.js` in the wheel. Python reads these package resources using `importlib.resources.files("anki_template_generator")`; resource lookup is independent of `Path.cwd()` and the repository checkout.

Custom HTML files and optional Component Mode user JavaScript are different: they are user resources named in JSON, must use relative paths, and are read relative to that JSON file. They are not loaded from Python package assets.

The v4 Content asset loader lives in `runtime/content_v4.py`. It concatenates `table_tokenizer.js` before `content_v4.js` using `importlib.resources`; keeping it separate avoids changing the legacy v3 bundle assembly.

## Component Mode v4 generation

The CLI dispatches `schema_version: 4` to `component_mode/generator_v4.py` before the existing v3 Component Mode path. V4 validates configuration, renders each Front/Back node with the standalone renderer that owns its contract, and resolves Back task results against the Front task map. It infers the Anki field list from `field_content` declarations plus the optional separate CardConfig field. The generator reads optional user JavaScript relative to `template.json`, embeds the dependency-ordered runtime once in each side, annotates the generated source configuration, and writes the standard template bundle.

The runtime assembler includes shared assets once: `bootstrap.js` and `interactions.js` when a runtime or action binding is needed; the bounded `card_config_v4.js` adapter applies allowed per-note List/Table separator overrides before parsers initialize; the Table tokenizer and Content parser precede dependent modules; attempt persistence precedes Answer, Relation, Reorder, or Randomized Cloze. Native Cloze remains Anki-native and needs no JavaScript by itself. A template containing only Scalar Content or Native Cloze does not receive an unnecessary script bundle. Relation initialization is explicitly invoked after its module is loaded; the other v4 modules initialize through their own browser lifecycle hooks.

Recursive `generate-all` skips the named v4 sample-data sidecar `note-fields.json`; this file contains test field values and is not a template config.

## Component Mode v4 theme assembly

The v4 theme layer is separate from the existing v3 stylesheet path. `anki_template_generator.themes` reads `assets/themes/<theme-id>/theme.json` and exposes theme discovery, immutable definitions, and scoped stylesheet assembly. A manifest declares ordered base CSS plus optional feature CSS; the loader emits base styles first, then feature styles in manifest order, and removes duplicate filenames. It resolves the same card-scope placeholder used by the existing assets.

The current Editorial manifest is intentionally incomplete as a v4 visual theme: it declares the shared `base.css` and `night-mode.css` foundation, plus dedicated v4 CSS for Answer and Reveal. Content, Relation, Reorder, Native Cloze, and Randomized Cloze currently have empty feature stylesheet lists. This records the actual state rather than treating the old v3 component styles as completed v4 layouts.

Theme identity is not part of the v4 template schema or CardConfig. A future v4 generator selects a theme outside the content/behavior contract and passes the features present on the card to this loader. The current v3 Component Mode generator and its CSS assembly remain unchanged. See [Component Mode v4 Theme Architecture](plans/COMPONENT_V4_THEME_ARCHITECTURE.md).

## Runtime assembly and output bundle

JavaScript assembly uses one builder. Its order is:

1. `bootstrap.js` for one-time event binding.
2. `interactions.js` when the selected Component Mode features require the Interaction Layer.
3. `repeatable.js` when a side (or a Custom HTML template) opts into repeatable lists.
4. `hint.js` when a side contains a Hint component.
5. `regex_input.js` when a side contains a Regex Input component.
6. `attempt_persistence.js` when either a Categorize or Sequence pair is configured; it provides shared synchronous context signatures, attempt IDs, storage keys, and guarded JSON storage operations.
7. `table_tokenizer.js` when either Activity pair is configured; it centralizes delimiter escaping, line-ending/blank-row normalization, and optional maximum column splitting.
8. `activity.js`, `activity_state.js`, and `activity_ui.js` when a Categorize pair is configured. The state module retains Categorize-specific validation and many-to-many answer semantics.
9. `sequence.js`, `sequence_state.js`, and `sequence_ui.js` when a Sequence pair is configured. The state module retains Sequence-specific ordered-ID validation and evaluation.
10. User JavaScript, when configured and non-empty.
11. Serialized Interaction Layer configuration, when present.

The selected runtime is embedded in generated HTML. Component Mode also writes `javascript.js` when its interaction/runtime features or user JavaScript require it. Custom HTML keeps the configured user JavaScript source in `javascript.js` when that resource is supplied; its required shared runtime is embedded in the HTML. A term-only Component Mode configuration has no `javascript.js`.

Component Mode's stylesheet is assembled from the Editorial CSS assets in this order: `base.css`, `components.css`, `repeatable.css`, `responsive.css`, `components-metadata.css`, `night-mode.css`, and `rich-content.css`. `hint.css`, `regex-input.css`, `activity.css`, and `sequence.css` are appended only when their corresponding components are configured, so unrelated templates keep their previous CSS output. Compact Term rules target only `.anki-component--term-compact`; Rich Content rules are scoped to its component/content classes and provide its Back surface, Night Mode surface colors, bounded proportional images, and overflow handling. Custom HTML uses the user's CSS resource unchanged.

Both modes write the bundle into `<output>/<template name>/`: `front.html`, `back.html`, `styling.css`, optional `javascript.js`, and `INSTALL.txt`. `packaging.py` preserves this write sequence and UTF-8 output. The separate JavaScript file is for inspection or editing according to the mode's installation instructions; it is not installed as another Anki template.

## Activity attempt context signatures

Categorize and Sequence use the same deterministic context-signature algorithm: stable JSON serialization followed by a synchronous 64-bit FNV-1a-style digest over UTF-16 code units. The returned value is prefixed with `fnv1a64-u16:` so the algorithm version is explicit. The implementation uses two 32-bit words and ordinary integer arithmetic; it does not depend on BigInt, Web Crypto, or asynchronous work, and both Front and Back calculate the same value in supported Anki WebViews. This is a non-cryptographic identity digest, not a security or integrity mechanism.

The persisted attempt shape remains at `schemaVersion: 1`, and the existing storage-key prefixes remain `atg:activity:v1:` and `atg:sequence:v1:`; neither the state schema nor key format needed to change. Attempts written by the previous 32-bit implementation have an unprefixed eight-hex-digit signature. They are intentionally not migrated: Back reports a context mismatch rather than restoring an attempt whose identity was established with the weaker digest. The next Front starts and saves a fresh attempt, replacing the stale entry for that card/activity pair.

## Interaction action resolution

> **ELI5 —** A binding names an action; the shared dispatcher routes it either to a global operation or to a control registered by a component/task.

The Interaction Runtime exposes `window.AnkiTemplate.registerGlobalAction(name, handler)` for global actions and `registerAction(element, name, handler)` for scoped actions. The registry remains an internal implementation detail; components must not mutate `_globalActions` directly. A duplicate registration does not replace the existing handler and produces a warning diagnostic. `dispatchAction(name)` and `getAvailableActions()` are the public dispatch/introspection methods.

### Global actions

The shared runtime registers:

- `audio.replay` — plays one visible audio target in the active section, then searches later visible sections in document order. Hidden components and hidden list items are skipped; it does not wrap backward.
- `diagnostics.toggle` — opens or closes the diagnostics overlay.
- `card.section_next` / `card.section_previous` — moves to the adjacent discoverable section and centers it in the viewport. The selector includes legacy v3 `.anki-component` wrappers and standalone v4 Content, Relation, Reorder, Answer, Reveal, and Randomized Cloze roots.
- `list.active.next` / `list.active.previous` — dispatches to the active list-like control when that control has registered handlers.
- `card.scroll_up` / `card.scroll_down` — scrolls by a viewport-relative amount.

The current section is selected on initialization and recalculated after card scrolling/resizing. Only visible sections are eligible. A section crossing the viewport's vertical center line takes priority; otherwise the nearest visible section is selected.

### V3 component actions

V3 repeatable components register scoped `<scope>.next`, `<scope>.previous`, and `<scope>.expand` handlers. The shared `list.active.previous/next` actions dispatch to a v3 repeatable List in `step` or `expand` mode, or to a progressive Hint on Front. Hint previous navigation moves only among already revealed levels and never restores the initial placeholder. These semantics describe the v3 component runtime.

### V4 task and Content actions

V4 uses its own standalone roots and task-specific registrations:

- **Content List — step:** the Content runtime registers `atg-v4-content-list.previous/next` on the List root and marks it as the active list target. The shared `list.active.previous/next` actions move through a v4 Content List in `presentation.mode: "step"`.
- **Content List — expand:** the on-card Show more/Show less button and the shared `list.active.previous/next` actions use the same expand state. `list.active.next` expands the list; `list.active.previous` collapses it.
- **Relation:** `relation.option_previous`, `relation.option_next`, `relation.question_previous`, `relation.question_next`, `relation.answer_toggle`, and `relation.overview_toggle`. Option-focus actions are view-aware: on Front they move through options; on Back they move through result cards. Question navigation and Overview apply to the Front task.
- **Reorder:** `reorder.item_focus_previous/next` separates focus from `reorder.item_move_up/down`. Focus actions work on Front and Back; movement applies to the Front attempt.
- **Reveal:** each Reveal task registers `reveal.<task-id>.previous/next`. These actions are task-scoped rather than aliases of the shared active-list actions.
- **Answer, Native Cloze, and Randomized Cloze:** the canonical examples have no learner-operated task actions. Answer uses a text input, Native Cloze delegates to Anki, and Randomized Cloze chooses/restores an alternative automatically.

Native Cloze currently emits the Anki cloze filter without a section wrapper. It is therefore not independently discoverable by the shared section/audio selector in a mixed composition. See [Interaction Action Audit](INTERACTION_ACTION_AUDIT.md) for the current inventory, exact example mappings, and follow-up items.

### Bindings and validation

The canonical v4 example mappings are documented in [examples/v4/README.md](../examples/v4/README.md). Vocabulary binds Left/Right to active-list navigation, Shift+Up/Down to section navigation, R/P to audio replay, and User Actions 1–6 to audio, section, list, and diagnostics actions. Slots 4/5 move through Step lists and expand/collapse Expand lists. Relation, Reorder, and Reveal show task-specific User Action mappings.

The v4 config validator currently checks that keyboard actions and User Action values are non-empty strings and that User Action slots are 1–8. It does not yet check that an action name is registered or compatible with the configured nodes; a typo can pass validation. The v3 configuration validator has separate component-aware checks. See the audit for this v4 validation gap.

The diagnostics collector initializes automatically when the Interaction Runtime is included. Its overlay is hidden by default and exposed through `diagnostics.toggle`; no tap hotspot or reserved keyboard shortcut is intercepted. Desktop users may bind a free key in `interaction.keyboard`. The overlay reports User Action bridge status, the last callback/result, active section/list target, and recent INFO/WARNING/ERROR events. Runtime code can report diagnostics through `window.AnkiTemplate.reportDiagnostic(level, code, message, context)`.

## Architecture history

This document describes the current implementation. Earlier proposals and audits are retained as historical design records, not as the source of truth for current behavior.

- [Post-Activity Architecture Audit](plans/POST_ACTIVITY_ARCHITECTURE_AUDIT.md) tracks the remaining implementation follow-ups.
- [Activity Architecture Audit](plans/ACTIVITY_ARCHITECTURE_AUDIT.md), [Activity Engine v1 Proposal](plans/ACTIVITY_ENGINE_V1_PROPOSAL.md), and [Sequence Activity Proposal](plans/SEQUENCE_ACTIVITY_PROPOSAL.md) record pre-implementation design snapshots.
- [Universal Content Model](plans/UNIVERSAL_CONTENT_MODEL.md) is research only; it is not an accepted schema or runtime contract.

Use [Implementation Status](STATUS.md) and this architecture document for current capabilities and limitations.

## Client boundary

Python validation and Node tests do not run Anki's template engine or confirm rendering in Anki's WebView. Focused owner-confirmed Anki checks are recorded for the Vocabulary/Editorial baseline, Hint, Regex Input, Rich Content, Categorize, and Sequence; their scope and remaining client limits are summarized in [Implementation Status](STATUS.md) and [Integrated Editorial Review](plans/INTEGRATED_EDITORIAL_REVIEW.md). This is not a claim that every client/version combination has passed a full matrix. Repeat the relevant procedure in [Testing](TESTING.md) only when a component changes or a concrete compatibility issue is investigated.
