# Testing and manual QA

## Automated checks

From the repository root:

~~~bash
python3 scripts/update_baseline.py --check
python3 -m unittest -v
python3 generator.py --help
python3 generator.py generate-all examples --output /tmp/anki-template-generator-batch-check
python3 generator.py generate examples/v3/01-basic-text/template.json --output /tmp/anki-template-generator-basic
python3 generator.py generate examples/v3/02-cloze-native/template.json --output /tmp/anki-template-generator-cloze
git diff --check
~~~

The `test_generator.py` suite currently has 79 tests and covers both generation modes, including the direct Activity-only inline-runtime regression, schema version 3, independent Front/Back composition, Header visibility, instance-scoped Term appearance, per-note CardConfig validation and generation, Hint behavior, Regex Input including multiple question prompts, text/HTML question rendering on both sides, Rich Content, structured collections, batch CSS packaging, stale-JavaScript cleanup, and CLI errors. Additional Activity suites cover parser/model/selection, attempt state and lifecycle, Categorize component validation and generation, and the controller state machine under Node. Sequence suites cover typed-table parsing, numeric canonical ordering, ordered-ID attempt persistence/evaluation, component pairing and generation, focus/move controller actions, and a Node-backed DOM/pointer harness for drag start, cancellation, successful reorder cleanup, and top/bottom edge auto-scroll. The harness does not emulate Anki's actual WebView or replace the manual drag checks. Node-backed runtime checks skip if Node is not installed. The GitHub Actions workflow also builds a fresh wheel, installs it into a clean virtual environment, and generates the `03-text-rich`, `06-categorize`, and `07-reorder` examples from outside the checkout to verify installed package resources. `--help` should list `generate` and `generate-all`; batch generation creates `combined.css` by default, while `--no-combined-css` disables it. The `01-basic-text` example contains repeatable Definition/Example components, so the generator embeds the field-list renderer and interaction runtime and writes an inspectable `javascript.js` bundle. With JavaScript unavailable, the original Anki field substitution remains visible as delimited source text; the enhanced per-item list rendering is not run. A Term-only Component Mode template and `02-cloze-native` do not require a JavaScript runtime. `03-text-rich` includes the repeatable and Hint runtimes plus its configured user JavaScript.

`python3 -m unittest -v` also runs a byte-level output baseline check. The compact input fixtures are under `tests/fixtures/baseline/`; `sha256.json` records a digest for each output file in four scenarios rather than storing copies of generated HTML/CSS/JavaScript. The test generates each scenario twice into temporary directories and reports mismatches by scenario and filename. The manifest includes Component Mode with and without JavaScript, and Custom HTML with the repeatable renderer both with and without a separate user JavaScript source. A missing `javascript.js` is part of each scenario's expected file set. Update this baseline only as a deliberate, reviewed behavior change after inspecting the per-file diff.

Use `python3 scripts/update_baseline.py --check` to regenerate every scenario twice and compare all output files with the committed manifest. It fails on non-deterministic output and lists every filename whose hash or presence changed. After reviewing the corresponding generated output, run `python3 scripts/update_baseline.py --write` to update the manifest in one operation. The `--write` mode also refuses non-deterministic output. Do not edit hashes manually; a baseline change is an explicit approval of the current generated output, not a way to silence a failing test.

The Component Mode CSS hashes also include scoped Rich Content and compact Term rules. Back HTML hashes reflect independent configured Front and Back arrays. The Component example's INSTALL hash reflects its explicitly configured DecisionMedia field. Generated Front/Back HTML hashes also cover the embedded source block and explanatory comments. Inspect per-file differences before changing the manifest.

The baseline test invokes `generator.py` with config and output paths outside its working directory; this also checks that Custom HTML resource paths remain relative to their config file. Separate tests check JS assembly order and its relationship to the inline script. Filesystem directory iteration order is not a portable contract; the generated file names, exact contents, and declared JavaScript assembly order are the baseline.

These checks do not run Anki's template engine and do not count as visual QA. The batch-generation test checks that `combined.css` contains each successful bundle's stylesheet in deterministic order and that `--no-combined-css` preserves the per-template files without writing the combined file.

## v4 visual regression

The Theme Preview Lab renders generated card HTML/CSS in Chromium and compares a curated screenshot set against committed visual baselines.

Install the isolated preview tooling as described in [Theme Preview Lab](THEME_PREVIEW_LAB.md), then run:

~~~bash
python3 scripts/theme_preview.py --output .preview-lab
~~~

The current baseline set contains 16 Vocabulary variants: Front/Back, Editorial/Aubade, phone/desktop, and Light/Night. The full-resolution PNGs are kept in the preview gallery; the committed comparison images are 48 × 48 samples to keep the repository baselines compact. A comparison requires the full screenshot dimensions to match and fails when more than 0.1% of sampled pixels exceed a 20-level RGB difference. This catches broad layout, spacing, surface, and hierarchy changes; it is not a full-resolution pixel-perfect test.

To intentionally accept a visual change, first inspect the full-resolution gallery and diagnostics, then run:

~~~bash
python3 scripts/theme_preview.py --update-visual-baselines --output .preview-lab
~~~

Review the changed JSON files under `tests/visual_baselines/` before committing them. Do not update baselines merely to make CI green. On CI, the `theme-preview-gallery` artifact includes the full screenshots and any generated `visual-diffs/`, including when the visual-regression step fails.

Chromium preview and screenshot regression do not run Anki's template engine or establish Anki Desktop/Mobile acceptance. Manual client checks remain separate.

## Component Mode v4 interaction and client QA

> **ELI5 —** CI verifies generated output and selected browser behavior. This checklist verifies the generated cards in Anki itself, including native User Action callbacks and WebView behavior.

Generate the canonical examples:

~~~bash
python3 generator.py generate-all examples/v4 --output /tmp/anki-template-v4-qa
~~~

For each example, install the generated Front, Back, and Styling according to its `INSTALL.txt`. Use the corresponding `note-fields.json` as the source for manual test-note values; those fixtures are examples of Anki field contents, not input to the generator. Record the Anki client/version, OS/device, and Light/Night Mode used.

### Vocabulary — PR #183 verification

Use `01-vocabulary` and verify:

1. Front shows the Term. Back shows the configured Term, Definitions, Examples, and Mnemonics sections in order.
2. Left/Right navigate the Definitions step List. The first/last item boundaries do nothing and do not wrap.
3. Shift+Up/Shift+Down move between discoverable sections. Confirm that the selected section is visibly marked by horizontal rules in both themes and Light/Night; scrolling should move that marker to the visible section.
4. R and P both invoke `audio.replay`. Add at least two known audio targets to the note so you can verify target order, and include one inside a hidden List item to confirm hidden audio is skipped.
5. Assign User Actions 1–6: audio replay; section previous/next; active List previous/next; diagnostics toggle. Confirm each configured slot reaches the expected action and that a boundary no-op does not move the section.
6. Check the Show more/Show less buttons on Examples and Mnemonics. For `expand` Lists, User Action 5 expands (Show more) and User Action 4 collapses (Show less); the on-card button uses the same state.

The manual Anki verification recorded for PR #183 remains pending. Node tests cover v4 Step and Expand list actions plus section navigation, but not audio replay in v4 or the native Anki User Action bridge.

### Relation — Select and many-to-many

For `02-relation-select`, assign User Actions 2/3 to move option focus, 6 to diagnostics, and 7 to toggle the focused option. Check focus separately from selected state, both boundaries, touch/tap selection, and Back evaluation.

For `03-relation-many-to-many`, additionally assign 4/5 to previous/next question and 8 to Overview. Confirm that assignments survive question changes and Overview transitions; on Back, verify matched, missing, and extra pairs. Check that the same 2/3 focus actions move through result cards on Back.

### Reorder

For `04-reorder`, assign 2/3 to focus and 4/5 to move the focused row. Check the first/last boundaries, keyboard Up/Down focus, Shift+Up/Down movement, pointer-handle dragging, and exact Front-to-Back order restoration. Try numeric positions such as 2 and 10 to confirm numeric rather than lexical evaluation.

### Reveal

For `06-reveal`, test the on-card reveal button, Left/Right, and User Actions 4/5. Check that Previous never restores the initial placeholder, and verify both `stop` and `cycle` behavior with representative configurations.

### Answer and Cloze

For `05-answer-regex`, enter correct, incorrect, and empty answers; confirm that Back restores the same randomly selected prompt and reports the expected result.

For `07-native-cloze`, use an Anki Cloze note type and confirm that Anki performs its native cloze deletion and card generation.

For `08-randomized-cloze`, confirm that Front selects one alternative and Back restores the same alternative. Keep the same set of cloze ordinals in every alternative. These three examples intentionally have no custom User Action mapping in the current contract.

### Shared client checks

Repeat the relevant interactions in AnkiMobile, Night Mode, and a narrow phone layout. Verify that controls remain tappable, focus/selected states are distinct, section headings do not collide with controls, and the card can still scroll normally. AnkiDroid-specific User Action integration is not implemented; do not treat AnkiMobile coverage as AnkiDroid coverage.

Use [Interaction Action Audit](INTERACTION_ACTION_AUDIT.md) for the complete mapping and known runtime/test gaps. Chromium preview and Node tests are not substitutes for these Anki checks.

## Repeatable step-navigation visibility

The `step` display mode adds Previous/Next controls to the component heading. When `show_label` is false, the heading text remains hidden but the navigation controls must still be visible and keyboard/User Action navigation must continue to work. Verify this on Definition List and Example List with labels both enabled and disabled.

## Component Mode CSS isolation QA

To verify that independently generated Component Mode card templates coexist in one Anki note type, create at least two configurations with different content and generate both bundles. Install each bundle's `front.html` and `back.html` into its own Anki Card Type. For a batch generated with the default settings, paste the output-root `combined.css` into the note type's shared Styling field once. Alternatively, append each bundle's individual `styling.css`. Confirm each card retains its own appearance on Front and Back. Repeat in Night Mode and on a narrow/mobile screen, and include a card with Hint and another with Regex Input so their optional CSS is checked too. The scope class should be identical between the Front and Back generated from one configuration, but different across different configurations. This automatic isolation applies to Component Mode's bundled CSS. Custom HTML Mode styling remains user-authored and must be namespaced by its author when several Custom HTML card templates share one note type.

Every generated `front.html` should begin with readable ATG comments and contain an inert `<template id="atg-source-config">` block. Confirm the block is absent from `back.html`. The source block is HTML-entity encoded to protect Anki template delimiters; in a browser/WebView DOM, recover the original JSON with `document.getElementById("atg-source-config").content.textContent`. The value should exactly match the original `template.json` text, and `data-source-sha256` should match its UTF-8 bytes. This is a source-preservation check, not a check that external resources referenced by the JSON have been embedded.

## Component labels and Term sizing

Generate `examples/v3/03-text-rich/template.json`. Confirm component labels (including `TERM`, `CORE`, and list field names) are hidden by default. Set `"show_label": true` on an individual Term, list, Collection, or Rich Content component and confirm only that component's heading appears. Set a custom `"label"` on a supported component and confirm the text changes. Try Term `font_size` values `small`, `medium`, `large`, and `xlarge` on both Front and Back. Confirm the word uses regular (not bold) weight and the size remains usable on a narrow phone screen and in Night Mode. The legacy `appearance: "compact"` option should continue to map to `medium`.

## Per-note CardConfig checks

Use `03-text-rich` to test note-level overrides for Term and repeatable text fields. Use `05-collection` with fields `Question`, `Choices`, and `CardConfig` to test a Collection override by ID: make the `choices` selection smaller, change Front/Back ordering independently, then clear `CardConfig` and confirm template defaults return. Also test malformed JSON, an unsupported option, invalid separators, invalid selection mode/count, and invalid Collection order; none should break the card, and Diagnostics should report a warning when available.

Generate `05-collection` and `06-categorize`. Confirm `INSTALL.txt` includes `CardConfig` for both. Leave it blank and verify default behavior. In Collection, override the `choices` selection and Front/Back ordering independently; in Categorize, override the selection mode/count and confirm Back restores the same attempt. Test invalid counts and ordering overrides to verify each falls back to the template setting and reports a warning.

## Editorial design-token pilot visual checkpoint

This is a focused visual review of the shared Editorial foundation, not the final functional QA matrix. Generate `01-basic-text`, `03-text-rich`, `04-answer-regex`, `06-categorize`, and `07-reorder`. Inspect Front and Back in Light and Night Mode at desktop width and a narrow phone width.

Compare the hierarchy of Term, component headings, list content, and Activity text. In particular, check that Sequence's row labels are comfortably readable; shared cards, controls, borders, focus states, and selected states feel like one Editorial system; success/error colors remain distinguishable in both modes; and the active-section and Back result-focus markers remain visible. Note any component that still feels visually out of family or any spacing/type scale that should change before extending the design system. This checkpoint does not replace the complete interaction and persistence checks below.

## Categorize Activity checks

Generate the dedicated example:

```bash
python3 generator.py generate examples/v3/06-categorize/template.json --output /tmp/anki-template-activity
```

Create a test note type with the fields listed in the generated `INSTALL.txt`. Use the example values from [the Activity README](../examples/v3/README.md#06-categorize).

**Current implementation note:** the Categorize information architecture was revised after the first Editorial pass. Earlier manual checks below do not verify the updated question navigator, hierarchy-first Back, or secondary matrix disclosure. Re-run the affected checks in Anki before closing this work.

On Front, verify that the duplicate “Selected answers” section is absent and that the category pool is the only selected-state display. The Previous / position / Next navigator must sit beside the question label, show current / total, and disable its arrows at the boundaries. The Overview action stays in the contextual header. Confirm that tapping Previous / Next changes only the current question and preserves assignments on the other questions.

The category pool is a multi-select control. Its marker must look like a checkbox, not a radio button. Check that selected state and current category focus are distinct: a selected category can remain selected while focus moves to another category. The full focused row must be visibly outlined/tinted; the generic outer green active-section rail must not appear on Categorize. Use User Actions 2/3 for category focus, 4/5 for question navigation, 7 to toggle the focused relation, and 8 to open/close Overview. Slot 6 remains Diagnostics; slot 7 must not interfere with Anki's A / Show Answer action. On the touchscreen, test category taps, the question navigator, Overview, and question rows inside Overview.

Overview must be a read-only hierarchy of questions and their selected category children, not chips or a matrix. Tapping a question row returns to that question; using “Back to editing” returns to the previously active question. Existing assignments and the category focus position must be preserved when switching views.

On Back, confirm that the exact Front attempt is restored. The primary view must be a question → category hierarchy. Verify all four relation states: selected/correct, missed/correct, selected/extra, and not selected. Neutral categories may be grouped into one “Not selected” child row, but no category name may be omitted. Open “Matrix overview” and confirm that it shows the same states as the hierarchy. Check fully correct, partially correct, incorrect (including extra selections), and unanswered questions; also verify that a category can have different states under different questions. Re-showing the Front should start a fresh attempt rather than carrying previous answers. Test both `source_to_target` and `target_to_source`, a blank distractor field, and Anki's actual line-break representation in delimited fields.

Use five categories and a larger set (for example 20), long category names, and a rich HTML dimension row. Check result focus with User Actions 2/3: it moves through question rows (not matrix cells) and keeps the focused question fully visible above AnkiMobile's native Bottom Bar, including the final result. Repeat in Night Mode and at narrow phone width. Node-backed tests cover parsing, multi-select state, the controller, hierarchy/matrix mapping, and bottom-bar clearance; they do not prove actual Anki WebView, storage, native User Actions, touch, or scrolling.

## Sequence Activity checks

Generate the dedicated example:

```bash
python3 generator.py generate examples/v3/07-reorder/template.json --output /tmp/anki-template-activity-sequence
```

Create a test note type with the single field `Clauses`, then install the generated Front, Back, and Styling. Use the rows from [the Sequence README](../examples/v3/README.md#07-reorder).

On Front, verify that all clauses appear in a shuffled order and the numeric positions are not shown. Tap a row's text to select it; the selected marker should remain on that row. Drag the dedicated handle to move the row. The handle alone disables touch scrolling for the duration of a drag; dragging the text area or the space between rows should still allow normal page scrolling. After a successful drag, the row should remain selected and the updated order should be saved.

For a list taller than the viewport, keep the dragged handle near the top or bottom viewport edge. The page (or nearest scrollable container) should continue scrolling while the pointer remains there, and the drop target should keep tracking the rows. Confirm that scrolling stops on release and cancellation. Repeat on AnkiMobile. The owner has manually confirmed that an interrupted drag clears transient indicators, does not commit an unfinished reorder, and leaves subsequent dragging usable; the client and version were not recorded.

For AnkiMobile / a controller, assign User Actions 2–5 as documented in the Sequence README. Slots 2/3 are view-aware: on Front they move focus between rows; on Back they move focus through result rows and scroll the focused result into view. Slots 4/5 move the focused row up/down on Front only. Confirm a move does not accidentally change which item is focused. On desktop keyboard, Up/Down move focus and Shift+Up/Shift+Down move the selected item. Check that the first/last item boundaries do nothing. The project owner has manually confirmed the Front-side Sequence User Actions 2–5; the client and version for that check were not recorded. Back result focus was manually confirmed by the project owner after PR #79; the client and version were not recorded.

On Back, confirm that the submitted order is restored exactly and that every position is compared with the canonical numeric order. Use User Actions 2/3 to move the green focus marker through the result rows; each focused row should be brought into view, including the final row above AnkiMobile's answer bar. Test one fully correct arrangement, one partially correct arrangement, and one completely incorrect arrangement. The project owner has manually confirmed exact Front-to-Back restoration and position evaluation; the client and version were not recorded. Also test duplicate display labels, position values such as 2 and 10 (numeric rather than lexical sorting), a gap in positions, duplicate position values (which should produce a Front data error), a blank row, and a source edit between Front and Back (which should reject restoration).

Repeat in Night Mode and at a narrow phone width. Test long labels and edge auto-scroll with a list longer than the viewport. Node tests cover the parser, state, evaluator, and controller; they do not prove Pointer Events, native User Actions, localStorage behavior, Anki template filters, or touch/scroll interaction in AnkiMobile. Front-side Sequence User Actions 2–5 and long-list edge auto-scroll have been manually confirmed by the project owner; the client/version for those specific checks was not recorded. Back-side result focus was manually confirmed by the project owner after PR #79; the client and version were not recorded. The owner reports that Sequence Night Mode and narrow-screen appearance both work; the client/version were not recorded. Broader WebView-specific touch/scroll behavior remains open.

## Legacy Collection checks — only for targeted maintenance

Collection is frozen legacy scope pending its future deactivation/migration. Run the following procedures only when modifying Collection or investigating a concrete regression; they are not part of routine Editorial release QA. Generate `05-collection` for Collection checks below. Generate `07-reorder` separately for Sequence/Reorder checks. Use the shared Basic note fields from [Universal Test Note](testing/UNIVERSAL_TEST_NOTE.md).

For `05-collection`, enter one row per line in the `Choices` field, for example:

```text
| true ~ aufstehen
| false ~ verstehen
| true ~ einkaufen
| false ~ bekommen
| true ~ anrufen
```

Confirm Front shows five selected values without correctness, Back shows the same five values with `+` / `−`, and a later card presentation can choose a different subset. Test fewer true rows than the requested balanced count, fewer false rows, malformed column counts, invalid boolean values, an escaped `\~`, empty input, and Night Mode. Confirm malformed rows do not prevent valid rows from displaying. Inspect skipped-row events in the Diagnostics overlay; collection warnings also fall back to the console when the diagnostics collector is unavailable.

For the Reorder example, enter the `Clauses` rows from `testing/UNIVERSAL_TEST_NOTE.md`. Confirm Front starts shuffled and Back restores the submitted order while showing the canonical numeric positions (including correct numeric ordering such as `2` before `10`). Test the actual Anki editor's line-break markup on Desktop and AnkiMobile; Python/Node tests cannot establish whether a client exposes the expected rendered text through the WebView's `innerText`.

For the Collection Editorial pass, confirm the Boolean/Text table uses open rows with thin horizontal separators and no nested row cards. On Back, the Boolean column should appear as compact semantic `+` / `−` source-data markers rather than checkboxes or circular badges. There is no numeric position column in this example; numeric position belongs to the separate Reorder/Sequence example. Confirm the Back-side Collection has no white inset panel, then check a narrow phone width and Night Mode. Also temporarily disable or remove the embedded card JavaScript and confirm the Collection source table stays invisible on Front (no raw Boolean values or row text are exposed); an empty Collection area is the expected no-JavaScript fallback.

## Wheel and installed CLI checks

The project uses the setuptools backend declared in `pyproject.toml`. Build a wheel from the repository root without editable installation:

```bash
python3 -m pip wheel --no-deps --no-build-isolation --wheel-dir /tmp/anki-template-generator-wheel .
```

`--no-build-isolation` uses the current environment's setuptools and avoids installing build tools during the check. It requires the declared backend (`setuptools>=68`) to already be available. Inspect the resulting `.whl` as a ZIP archive and confirm it contains every `*.py` module under `src/anki_template_generator/`, all files under `assets/runtime/` and `assets/themes/editorial/`, and the `anki_template_generator.cli:main` console entry point. Confirm that wheel metadata has no `Requires-Dist` entries and that the archive has no `tests/`, baseline, or `examples/v3/` files.

This command checks the wheel against the source tree (run it from the repository root):

```bash
python3 - <<'PY'
from pathlib import Path
from zipfile import ZipFile

wheel = next(Path("/tmp/anki-template-generator-wheel").glob("*.whl"))
source = Path("src/anki_template_generator")
python_files = {path.relative_to("src").as_posix() for path in source.rglob("*.py")}
asset_files = {
    path.relative_to("src").as_posix()
    for path in (source / "assets").rglob("*")
    if path.is_file()
}
with ZipFile(wheel) as archive:
    names = set(archive.namelist())
    assert python_files <= names, python_files - names
    assert asset_files <= names, asset_files - names
    assert not any(
        "baseline" in name or name.startswith(("tests/", "examples/v3/", "test_generator"))
        for name in names
    )
    metadata = archive.read(next(name for name in names if name.endswith(".dist-info/METADATA"))).decode()
    entry_points = archive.read(next(name for name in names if name.endswith(".dist-info/entry_points.txt"))).decode()
    assert "Requires-Dist:" not in metadata
    assert "anki-template-generator = anki_template_generator.cli:main" in entry_points
print("wheel modules, assets, metadata, and console entry point verified")
PY
```

Install the wheel into a separate, non-editable virtual environment. For example, where Python's `venv` support is installed:

```bash
python3 -m venv /tmp/anki-template-generator-venv
/tmp/anki-template-generator-venv/bin/python -m pip install --no-deps /tmp/anki-template-generator-wheel/*.whl
```

If the Python installation has no `ensurepip`/`venv` support, an already available `virtualenv` utility can create the same isolated environment; this was needed in the environment used for the Stage D check:

```bash
virtualenv --no-download --python "$(command -v python3)" /tmp/anki-template-generator-venv
/tmp/anki-template-generator-venv/bin/python -m pip install --no-deps /tmp/anki-template-generator-wheel/*.whl
```

This fallback requires the `virtualenv` utility to be present; it is not a project runtime dependency. Do not use `pip install -e .` for this verification.

From a directory outside the repository, check the installed command and both modes. Keep the Custom HTML fixture's JSON and relative resources together:

```bash
mkdir -p /tmp/anki-template-generator-custom-html
cp tests/fixtures/baseline/custom_html/template.json /tmp/anki-template-generator-custom-html/
cp tests/fixtures/baseline/custom_html/front.html /tmp/anki-template-generator-custom-html/
cp tests/fixtures/baseline/custom_html/back.html /tmp/anki-template-generator-custom-html/
cp tests/fixtures/baseline/custom_html/styling.css /tmp/anki-template-generator-custom-html/
cp tests/fixtures/baseline/custom_html/javascript.js /tmp/anki-template-generator-custom-html/

REPO="$(pwd)"
cd /tmp
/tmp/anki-template-generator-venv/bin/python -c 'import anki_template_generator; print(anki_template_generator.__file__)'
/tmp/anki-template-generator-venv/bin/anki-template-generator --help
/tmp/anki-template-generator-venv/bin/anki-template-generator generate "$REPO/examples/v3/03-text-rich/template.json" --output /tmp/anki-template-generator-installed-component
/tmp/anki-template-generator-venv/bin/anki-template-generator generate /tmp/anki-template-generator-custom-html/template.json --output /tmp/anki-template-generator-installed-custom-html
```

Run the installed CLI command block from the repository root so the `REPO` variable captures the checkout path before changing directories. Confirm that the printed module path is inside the virtual environment rather than the checkout, both outputs contain the expected bundle files, and package CSS/JS loads from the wheel. Compare generated files by name and SHA-256 with `tests/fixtures/baseline/sha256.json`; the unit suite performs this comparison for four scenarios and also checks that term-only Component Mode omits `javascript.js`. Check the wheel's metadata for the absence of runtime dependency declarations rather than inferring this from a successful local import.

## Batch generation and installation boundary

Generate all configurations under a directory in one run:

```bash
python3 generator.py generate-all path/to/templates --output /tmp/anki-template-bundles
```

The command searches recursively for JSON files, creates one bundle per valid configuration, and preserves the source subdirectory structure under the output directory. It does not modify the source directory, connect to Anki, or install/update templates in a collection. If some configurations fail, the other valid bundles are still generated and the command exits with a non-zero status; review the reported errors before installing.

Anki templates are attached to **note types**, not individual notes. Replacing Front, Back, and Styling for a note type updates every note that uses that note type. It does not update other note types. To update a collection that uses several note types, install the matching generated bundle separately for each note type, following that bundle's `INSTALL.txt`. The generator currently has no automatic Anki synchronization or bulk-install command.

## Reusable test note

For one reusable Basic note that exercises every Basic example, use the field values and setup instructions in [the Universal Test Bench](testing/UNIVERSAL_TEST_NOTE.md). The same note can be reused while replacing the installed template for each Basic example. The Native Cloze example is the only exception because it requires Anki's Cloze note type; the test-note document describes the separate Cloze note.

## Manual Anki Desktop check

Use a separate Anki profile. Record the Anki Desktop version and OS.

1. Generate the example with the command above.
2. Create a Basic test note type and add every field listed in the generated `INSTALL.txt`, preserving its order. For reuse across other Basic examples, the complete field-value fixture is in [Universal Test Note](testing/UNIVERSAL_TEST_NOTE.md).
3. In the Cards editor, copy the contents of `front.html`, `back.html`, and `styling.css` into their corresponding slots. Do not install `javascript.js` separately; JavaScript is embedded in the HTML.
4. Add a note with these values:

   - `Term`: `abandon`
   - `Definitions`: `to leave behind | to give up completely | a third definition`
   - `Examples`: `<em>She abandoned the plan.</em> | They abandoned the old house. | The team abandoned the project. | A fourth example.`
   - `Mnemonics`: `Think of a band on the run. | Imagine leaving a banner behind.`
   - `POS`: `verb`
   - `CEFR`: `B2`

5. On Front, check the Header and primary term. On Back, check that the configured Header appears according to `header.show_on`, and that Term appears as compact context because it is explicitly present in the Back array.
6. Confirm the three repeatable lists render correctly. Definitions and Examples initially show one value with `N / Total` navigation in their title rows; Mnemonics use `Show more`. Check each list's on-card controls and disabled states. Then test the universal active-list actions: they should step the eligible list (Definitions or Examples) inside the active section. Only partially or fully visible sections can become active; when the viewport center line crosses a section, that section wins. Scroll to change the active section.
7. Check the `Examples` HTML item renders italic text. Switch Anki to Night Mode and check contrast, title/navigation wrapping, and a narrow/mobile-sized window without clipping.
8. Temporarily test `display.mode` values `all`, `limit` (with a positive `limit`), `expand`, and `step`. Check empty fields and confirm each side contains only its configured components; Custom HTML `FrontSide` behavior is covered separately by its own templates.
9. Check audio replay with multiple audio elements in the card: the configured `audio.replay` action (slot 1 or the `r` key) should play only one audio target in the active component. In `step` and `expand` lists, audio in hidden items must be skipped. When the active component has no visible audio, the first visible audio in a following component is used; earlier components are not searched. The example's `p` shortcut (`custom.replayWord`) should behave identically. This controls manual replay only; Anki's own automatic card-audio playback is separate.
10. In AnkiMobile or AnkiDroid, assign User Actions slots 2–5 from the example to taps, swipes, or gamepad controls using the client's action settings. Slot 2 moves the active section up (previous component); slot 3 moves it down (next component). Slot 4 moves content left/back; slot 5 moves it right/forward. On Back, verify that slots 4/5 step Definitions or Examples when the corresponding section is active. For an `expand` list, slot 5 expands (`Show more` / `Show less`) and slot 4 collapses it. On Front, slot 5 reveals the next Hint level; slot 4 moves backward among revealed levels but stops at the first and never restores the initial `?`. Confirm that using 4/5 does not change the active section. On desktop keyboard, Left/Right step the active list (or Hint on Front); Shift+Up/Shift+Down move between sections. Plain Up/Down remain available for normal card scrolling. These client checks are not covered by the Node tests.

### Debugging User Actions on AnkiMobile

The diagnostics collector is initialized automatically whenever the Interaction Runtime is included. The panel remains hidden by default and no card clicks or reserved keyboard shortcuts are intercepted. Assign `diagnostics.toggle` to an available User Action slot; the Component Mode example uses slot 6. In AnkiMobile, open the tools menu and invoke `User Action 6`, or assign that action to the top bar in AnkiMobile preferences. The same action can be assigned to a tap, swipe, or gamepad button using the client's normal controls.

For manual client checks, use a bundle generated from the current source, not an older copy already under `generated/`. Generate it locally with:

```bash
python3 generator.py generate examples/v3/03-text-rich/template.json --output generated
```

On desktop, add an optional keyboard binding to `interaction.keyboard`, for example:

```json
{"key": "F8", "action": "diagnostics.toggle", "prevent_default": true}
```

Choose a key that does not conflict with Anki or other shortcuts in your setup. Escape or Close dismisses the panel. Explicitly setting `"debug": true` inside `interaction` still opens the panel immediately for focused troubleshooting. The overlay does not move card content. When open, its red outline marks the active component; when closed, the active component keeps only the subtle left-side marker.

1. Confirm the configured slots show `BRIDGE READY`.
2. Open the card's gear menu and tap the matching `User Action N` entry.
3. Check `Last User Action`:
   - `no callback received yet` means the card has not received a call to its bridge.
   - `SUCCESS` means the configured action ran.
   - `returned false` means the callback arrived, but the active section has no matching control or the action was already at a boundary.
   - `CONFLICT` or `NOT INSTALLED` means the JavaScript bridge was not installed as expected.

If a slot says `BRIDGE READY` but remains at `no callback received yet` after invoking the corresponding User Action, verify that the same slot number is selected in AnkiMobile and that the newly generated card template was installed. AnkiMobile documents User Actions as calls to the template's `userJs1`–`userJs8` JavaScript functions. The panel can be closed with its Close button or Escape; it can also be toggled with the same User Action or an explicitly configured keyboard binding.

Record the client version, OS, steps completed, and any rendering/interaction differences. Until this procedure is performed, visual and client-specific status remains unverified.

## Manual Hint check

Hint is included in `examples/v3/03-text-rich/template.json` and was manually tested and confirmed working in Anki on 2026-12-22. The following procedure is retained as a targeted regression checklist when Hint rendering or runtime changes: use the Basic test note described in `testing/UNIVERSAL_TEST_NOTE.md`. Test `Hints` values `d__ H___|d__ Hund`, a single hint, and an empty value. Confirm Hint levels preserve their field order by default; temporarily set `"order": "random"` and verify that they are shuffled. Confirm the placeholder appears first, the counter starts at `0 / N`, `stop` disables at the last hint, `cycle` wraps to the first actual hint without showing the placeholder again, and empty fields hide the component. When testing active navigation, slot 4 moves backward only between revealed hints; it must not restore the initial `?` placeholder. Visually confirm the control is an open row bounded by quiet rules, the progress count remains secondary, the next-step cue disappears when `stop` reaches its last hint, and the disabled state looks muted without shrinking the 44px touch target. Check the active-section tint, Night Mode, and a narrow window. These checks are not replaced by the Node tests.

## Manual Rich Content check

The owner confirmed Rich Content in its actual Anki card context on 2026-12-22. Keep this procedure as a regression checklist when the component, its CSS, or the Anki field/media wrapping changes: use the `DecisionMedia` field in [the rich-text example](../examples/v3/README.md#03-text-rich) with ordinary text, authored HTML, an image inserted by Anki's editor, and an Anki audio reference. Confirm that the field is wrapped as expected and Anki handles its own media references. The generator does not inspect, convert, or manage this content. Python and Node checks do not verify image/audio rendering in Anki.

## Manual Activity Dimension rich-content check

Generate `examples/v3/06-categorize/template.json` and install the paired Front/Back templates in a test note type. In a dimension field, compare a plain row such as `| berlin ~ Berlin` with a rich row such as `| munich ~ Munich ~ <img src="munich.png" alt="Munich">`. Add the referenced image to Anki's media collection. Confirm that the rich representation appears for the question, answer-pool choice, selected-answer chip, and Back result, while the two-part row still displays its short text. Also check the Overview, Target → Source direction, Night Mode, and a narrow/mobile screen. Rich content is carried into the saved attempt so it should remain identical on Back. This is HTML rendering only; audio playback controls and media packaging are not part of this change.

## Manual list ordering check

Generate `examples/v3/03-text-rich/template.json`. Confirm Definitions, Examples, and Mnemonics are shuffled by default. Set `"order": "original"` on one list and regenerate; confirm that list follows the source field order. The Hint in `03-text-rich` inherits source order by default; set `"order": "random"` only when shuffling is intentional. For a `step` list, confirm that navigation follows the shuffled sequence.

## Manual Regex Input check

The owner confirmed Regex Input in Anki on 2026-12-22. Keep this procedure as a regression checklist when the Regex Input/Answer Reveal implementation changes: generate `examples/v3/04-answer-regex/template.json` and install the templates in a Basic note type. Create the fields listed in the generated `INSTALL.txt`: `AnswerRegex`, `Questions`, and `Term`. Set `Term` to `Hund`, `Questions` to `What is the German word for dog? | Translate “dog” into German.`, and `AnswerRegex` to `/(der\s*)?Hund/i`. On Front, confirm the prompt and answer sit inside one open Editorial section bounded by quiet horizontal rules. The small `Question` and `Your answer` captions should read as restrained metadata; the prompt uses serif reading typography and the answer field is an open underline, not a large filled box. Because Front contains only one rendered component, it must not show an active-section marker. The input must remain at least 44px high and show a clear focus indicator; check a long prompt and a narrow phone width. Confirm that there is only one input and no submit button. Type `Hund`, then use Anki Show Answer; Back should show the same selected question first, followed by the compact Term as the correct answer with a solid green underline, without visible status text. When Back has multiple rendered components, only the currently active component should receive the horizontal rule-and-tint marker; it must never use the generic vertical green rail. Repeat with `Katze`; Term should receive an orange dashed underline. An empty answer should also produce the orange dashed state. Set an invalid regular expression and confirm the Term receives a muted-gray dotted underline. Reopen/review the card several times to verify the prompt can vary. Also check empty Questions and Night Mode. The selected question index and typed input are saved in guarded `localStorage`; if storage is unavailable, the first question is used and Back cannot show answer feedback.
