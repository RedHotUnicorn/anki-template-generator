# Implementation status

Status reflects the current package source, automated test suite, baseline, and recorded Stage A–D verification. Passing Python or Node checks does not establish client-side rendering acceptance.

## Implemented

- The modular Python Core migration (Stages A–D) is complete. The implementation uses the `src/anki_template_generator/` package; the root `generator.py` remains a compatibility wrapper. The CLI also supports recursive `generate-all`, preserving source subdirectories under the output root and continuing after per-file errors.
- Setuptools discovers the package from `src/`, includes CSS/JS package data, and exposes the `anki-template-generator` console command. The project requires Python 3.11 or newer and has no runtime dependencies.
- A wheel was previously built and inspected before the Hint component was added. A fresh wheel check is still needed after the addition of the Hint Python module and conditional CSS/JavaScript assets.
- Package CSS and JavaScript are loaded through `importlib.resources`, independent of the current working directory. Custom HTML resources remain relative to their configuration file.
- Component Mode and Custom HTML Mode remain implemented. The static Component Registry holds component identifiers, repeatability, allowed options, content requirements, and renderers. `hint` progressively reveals delimited plain-text levels and supports `stop` and `cycle`; `rich_content` wraps and directly inserts one complete Anki field without parsing it or processing media. Dedicated Image and Audio Components are not implemented.
- Component Mode uses required schema version 3. Front and Back are independent ordered component arrays; nothing is copied automatically between sides. Headers are controlled independently by `header.show_on`. `term.appearance` supports instance-scoped `default` and `compact` styles. Regex Input silently saves the selected question index and typed answer for a paired Back-side `answer_reveal`; Back checks the answer against the linked pattern. Repeatable lists and Hint support random-by-default or explicit original ordering.
- A standalone Activity runtime module now contains the hand-editable facts/dimensions/distractors parser, both-direction relation model, and `all` / `random` / `balanced` selection with group minimums and independent item/group shuffling. It is intentionally not connected to Component Mode or generated card bundles yet; no Activity UI or Front/Back state is implemented. Its isolated Node-backed tests are in `test_activity_runtime.py`.
- The `collection` component reads hand-editable delimited tables from one Anki field. It validates `text`/`boolean`/`number` columns, supports `all`, `random`, `balanced`, and `all_correct` selection, original/random/typed-column ordering, and restores Front selection on Back through guarded `localStorage`. Malformed rows are skipped individually and reported through the diagnostics collector when available (otherwise via `console.warn`). Choices and SQL clause-order examples live in `examples/collections/`.
- When the Interaction Runtime is included, a diagnostics collector is initialized automatically and its overlay remains hidden by default. It records bounded INFO/WARNING/ERROR events, exposes a reporting API for components, and captures unhandled JavaScript errors/rejections. The panel is exposed as `diagnostics.toggle` and is intended to be assigned to an AnkiMobile User Action slot; the Component Mode example uses slot 6. There is no hidden tap hotspot or reserved keyboard shortcut. Desktop keyboard activation is opt-in through `interaction.keyboard`; explicit `interaction.debug: true` opens the panel immediately.

## Automated coverage and baseline

The current `test_generator.py` suite contains **75 tests**. A separate `test_activity_runtime.py` suite exercises the isolated Activity parser, Direction Model, and Selection Engine under Node. It covers both modes, schema version 3 validation, independent Front/Back composition, Header visibility, Term font sizing and component labels, Hint ordering and behavior, Regex Input automatic answer saving and Back-side checking, component registry behavior, Rich Content validation/rendering, HTML repeatable lists, typed collection parsing, stale-JavaScript cleanup, runtime ordering, inline and standalone JavaScript relationships, and local/installed CLI error handling. Node-backed runtime checks run when Node is available.

The SHA-256 baseline has four scenarios: Component Mode with and without generated JavaScript, and Custom HTML with the repeatable renderer with and without a separate user JavaScript source. Every expected output file is checked by name and digest, and generation is repeated to check reproducibility. The Component Mode Back and INSTALL hashes are updated for independent-side rendering and the already-present DecisionMedia field in the example; CSS hashes include scoped Rich Content and the responsive Term font-size rules. Custom HTML template markup, CSS, and standalone user JavaScript remain unchanged; the shared repeatable runtime hash changes because it now checks for an optional local CardConfig field before applying list rendering. Wheel smoke checks additionally verified installed generation and package resources from a working directory outside the repository.

## Not confirmed in Anki clients

No manual Anki-client QA is recorded as complete. Structured collection row parsing, Anki's field HTML line-break representation, selection restoration, and collection appearance still require manual verification in Anki Desktop and AnkiMobile. The hidden diagnostics overlay and its five-tap AnkiMobile gesture also require manual verification. Hint behavior also needs visual verification in Anki Desktop, including the placeholder, level counter, stop/cycle modes, empty fields, and Night Mode. Python tests, Node execution, baseline comparison, and installed-wheel smoke tests do not run Anki's template engine or confirm client rendering. These still require the separate manual procedure in [Testing](TESTING.md), including Front/Back composition, `FrontSide`, Night Mode, narrow layouts, WebView reuse, keyboard behavior, and AnkiMobile User Actions. AnkiDroid-specific User Action integration is not implemented.

## Remaining product gaps

- **Activity Engine integration:** the isolated data/model/selection layer is present, but Component Mode configuration, card UI, persisted attempt state, and Back-side answer evaluation are not implemented.
- **Image/Audio Components:** absent. Rich Content displays a complete field, while Anki remains responsible for processing its HTML and native media references. The generator does not add dedicated media components or manage media files.
- **Theme System:** Component Mode supports only the `editorial` theme.
- **Preview Engine:** no renderer emulates Anki conditions, filters, special fields, and `FrontSide` before installation.
- **Visual verification:** perform and record the manual Anki checks before claiming client-side acceptance.

## Outside the active product

Card-data validation or transformation, TSV/APKG export, note identity (`_note_id`/GUID), and media packaging are not part of the current package or CLI. Historical generated snapshots may remain in the workspace; they are artifacts, not supported commands.
