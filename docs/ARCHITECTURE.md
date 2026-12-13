# Architecture

This document describes the implementation currently present in the repository.

## Package and entry points

The Python implementation is the `anki_template_generator` package under `src/anki_template_generator/`. Setuptools discovers packages from `src/`; the installed `anki-template-generator` console command calls `anki_template_generator.cli:main`. The package requires Python 3.11 or newer and declares no runtime dependencies.

The root `generator.py` is a source-checkout and legacy-import compatibility wrapper. When run from a checkout, it adds that checkout's `src/` directory to `sys.path`, delegates command handling to the package CLI, and re-exports names used by existing direct imports. It does not contain a second implementation. The installed command imports the installed package and does not rely on the repository or current working directory.

## Module responsibilities

- `cli.py` parses `generate`, reads JSON, dispatches Component Mode or Custom HTML Mode, and reports successful output paths.
- `config/common.py`, `config/component.py`, and `config/custom_html.py` validate and normalize common values and mode-specific configuration. The Component Mode validator uses the registry for component types and options.
- `components/registry.py` defines the static `COMPONENT_REGISTRY`. Each `ComponentDefinition` records its identifier, whether it is repeatable, allowed options, default `item_style`, and HTML renderer. The derived type/renderer collections are compatibility views of this registry, not independent sources of component metadata.
- `components/term.py`, `components/repeatable.py`, `components/rich_content.py`, `components/hint.py`, `components/cloze.py`, and `components/regex_input.py` render component markup. `components/rendering.py` selects a registered renderer and builds Header markup. Renderers do not import the CLI or validators.
- `component_mode/generator.py` orchestrates Component Mode: it validates configuration, renders Front and Back, selects runtime code, loads Editorial CSS, and hands the result to the file writer.
- `custom_html/validation.py` checks user-authored Anki template syntax. `custom_html/resources.py` reads resources declared by the user, and `custom_html/generator.py` validates, embeds applicable scripts, and packages Custom HTML output.
- `rendering/html.py` and `rendering/scripts.py` provide shared HTML helpers and inline JavaScript insertion.
- `runtime/resources.py` loads the package's CSS/JS assets; `runtime/bundle.py` assembles JavaScript sources in their declared order.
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

Component Mode requires `schema_version: 2` and accepts `term`, `hint`, `cloze`, `regex_input`, `answer_reveal`, `definition_list`, `example_list`, `mnemonic`, and `rich_content`. The `front` and `back` arrays are independent compositions: each side renders only its own configured components, in array order. The generator does not insert `FrontSide` or copy Front components to Back. A Term needed on Back must be explicitly listed there. It infers fields from component and metadata references and rejects a separate `fields` array. The Editorial theme is the only supported Component Mode theme. Header remains a separate page-level feature; `header.show_on` selects Front and/or Back independently.

The non-repeatable `term` component accepts the optional instance-level `appearance` setting: `default` (also the default when omitted) or `compact`. Compact styling is scoped to the marked Term instance and adds no JavaScript.

The non-repeatable `cloze` component emits Anki's native `{{cloze:Field}}` filter and therefore requires an Anki Cloze note type. The generator does not parse or implement cloze markers.

The non-repeatable `regex_input` component renders a text input and reads a JavaScript regular expression from its referenced Anki field. It accepts a raw pattern or `/pattern/flags`; supported flags are `i`, `m`, `s`, and `u`. Matching requires the entire entered string to match. Invalid patterns are displayed as errors; the typed answer is not persisted. An optional `questions_field` references a delimited plain-text list in `field_content`; exactly one question variant is randomly selected on Front and shown above the shared answer input. Every variant is checked against the same regular expression. An optional stable `id` links the component to `answer_reveal` on Back. The selected question index is stored through guarded `localStorage` access; if storage is unavailable, the first question is selected so Front and Back still agree. The field-list and Regex Input runtimes are included only on sides that need them.

The non-repeatable `answer_reveal` component is Back-only. Its `for` option references the `id` of a Regex Input on Front, and its `field` names the correct-answer field. When the linked Regex Input has `questions_field`, Answer Reveal displays the same selected question and the correct answer. It does not copy all of Front or use `FrontSide`; a separately configured `term` can use `appearance: "compact"` on Back.


The non-repeatable `hint` component displays delimited plain-text levels from an Anki field. Its `field_content` descriptor must use `format: "delimited"`, `shape: "list"` and `item_mode: "text"`. `placeholder` defaults to `?`; `behavior` is `stop` (default) or `cycle`; `order` is `random` (default) or `original`. The level counter starts at `0 / N`; empty fields hide the component. Use `order: "original"` when the sequence itself is meaningful.

The repeatable `definition_list`, `example_list`, and `mnemonic` components also use `order: "random"` by default. Set `order: "original"` to preserve the value order from the Anki field. Shuffling happens once before the selected display mode is applied, so `step`, `expand`, and `limit` use the same shuffled sequence for that card display.


`rich_content` is a non-repeatable whole-field renderer. Its configuration requires `type` and `field`, and accepts optional `label`, which defaults to a readable form of the field name:

```json
{"type": "rich_content", "field": "Explanation", "label": "Explanation"}
```

The renderer wraps the direct Anki substitution `{{Explanation}}` in a field guard, so Anki hides the component for an empty field. The inserted field value is not parsed or escaped by Python. Anki handles its own field and media processing; the generator does not recognize image, audio, or other content formats and does not manage media files. The component adds no JavaScript and is not repeatable.

Custom HTML Mode accepts user-authored Front, Back, CSS, and optional JavaScript. It checks declared fields, known Anki template constructs, conditional blocks, and `FrontSide`; unfamiliar syntax can be reported as a warning because this validator is not Anki's template engine. Custom HTML can opt into the shared repeatable renderer with `data-anki-list`.

## Package assets and user resources

The package-owned assets are stored under `src/anki_template_generator/assets/`:

- `themes/editorial/` contains the base Editorial CSS files; `hint.css` and `regex-input.css` are appended only when their respective components are configured.
- `runtime/` contains `bootstrap.js`, `interactions.js`, `repeatable.js`, `hint.js`, and `regex_input.js`.

Setuptools explicitly includes `assets/themes/editorial/*.css` and `assets/runtime/*.js` in the wheel. Python reads these package resources using `importlib.resources.files("anki_template_generator")`; resource lookup is independent of `Path.cwd()` and the repository checkout.

Custom HTML files and optional Component Mode user JavaScript are different: they are user resources named in JSON, must use relative paths, and are read relative to that JSON file. They are not loaded from Python package assets.

## Runtime assembly and output bundle

JavaScript assembly uses one builder. Its order is:

1. `bootstrap.js` for one-time event binding.
2. `interactions.js` when the selected Component Mode features require the Interaction Layer.
3. `repeatable.js` when a side (or a Custom HTML template) opts into repeatable lists.
4. `hint.js` when a side contains a Hint component.
5. `regex_input.js` when a side contains a Regex Input component.
6. User JavaScript, when configured and non-empty.
6. Serialized Interaction Layer configuration, when present.

The selected runtime is embedded in generated HTML. Component Mode also writes `javascript.js` when its interaction/runtime features or user JavaScript require it. Custom HTML keeps the configured user JavaScript source in `javascript.js` when that resource is supplied; its required shared runtime is embedded in the HTML. A term-only Component Mode configuration has no `javascript.js`.

Component Mode's stylesheet is assembled from the Editorial CSS assets in this order: `base.css`, `components.css`, `repeatable.css`, `responsive.css`, `components-metadata.css`, `night-mode.css`, and `rich-content.css`. `hint.css` and `regex-input.css` are appended only when their corresponding components are configured, so unrelated templates keep their previous CSS output. Compact Term rules target only `.anki-component--term-compact`; Rich Content rules are scoped to its component/content classes and provide its Back surface, Night Mode surface colors, bounded proportional images, and overflow handling. Custom HTML uses the user's CSS resource unchanged.

Both modes write the bundle into `<output>/<template name>/`: `front.html`, `back.html`, `styling.css`, optional `javascript.js`, and `INSTALL.txt`. `packaging.py` preserves this write sequence and UTF-8 output. The separate JavaScript file is for inspection or editing according to the mode's installation instructions; it is not installed as another Anki template.

## Client boundary

Python validation and Node tests do not run Anki's template engine or confirm rendering in Anki's WebView. Front/Back composition, `FrontSide`, Night Mode, narrow layouts, JavaScript behavior, and client-specific interactions still require the manual Anki procedure in [Testing](TESTING.md). No visual Anki-client QA is recorded as complete.
