# Implementation status

Status reflects the current package source, automated test suite, baseline, and recorded Stage A–D verification. Passing Python or Node checks does not establish client-side rendering acceptance.

## Implemented

- The modular Python Core migration (Stages A–D) is complete. The implementation uses the `src/anki_template_generator/` package; the root `generator.py` remains a compatibility wrapper.
- Setuptools discovers the package from `src/`, includes CSS/JS package data, and exposes the `anki-template-generator` console command. The project requires Python 3.11 or newer and has no runtime dependencies.
- A wheel was built and inspected: it contained all 25 Python modules and all 10 CSS/JS assets, had no runtime dependency metadata, and did not include tests, baseline fixtures, or examples. The wheel was installed into a temporary non-editable environment and the installed command generated both modes from outside the repository.
- Package CSS and JavaScript are loaded through `importlib.resources`, independent of the current working directory. Custom HTML resources remain relative to their configuration file.
- Component Mode and Custom HTML Mode remain implemented. The static Component Registry holds component identifiers, repeatability, allowed options, default `item_style`, and renderers. The non-repeatable `rich_content` component wraps and directly inserts one complete Anki field on Front or Back; it does not parse the field or process media. Dedicated Image and Audio Components are not implemented.
- Component Mode uses required schema version 1. Front and Back are independent ordered component arrays; nothing is copied automatically between sides. Headers are controlled independently by `header.show_on`. `term.appearance` supports instance-scoped `default` and `compact` styles.

## Automated coverage and baseline

The current `test_generator.py` suite contains **30 tests**. It covers both modes, schema version validation, independent Front/Back composition, Header visibility, Term appearance, component registry behavior, Rich Content validation/rendering, repeatable list modes, runtime ordering, inline and standalone JavaScript relationships, and CLI error behavior. Node-backed runtime checks run when Node is available.

The SHA-256 baseline has four scenarios: Component Mode with and without generated JavaScript, and Custom HTML with the repeatable renderer with and without a separate user JavaScript source. Every expected output file is checked by name and digest, and generation is repeated to check reproducibility. The Component Mode Back and INSTALL hashes are updated for independent-side rendering and the already-present DecisionMedia field in the example; CSS hashes include the previously added scoped Rich Content and compact Term rules. Custom HTML output hashes remain unchanged. Wheel smoke checks additionally verified installed generation and package resources from a working directory outside the repository.

## Not confirmed in Anki clients

No manual Anki-client QA is recorded as complete. Python tests, Node execution, baseline comparison, and installed-wheel smoke tests do not run Anki's template engine or confirm client rendering. These still require the separate manual procedure in [Testing](TESTING.md), including Front/Back composition, `FrontSide`, Night Mode, narrow layouts, WebView reuse, keyboard behavior, and AnkiMobile User Actions. AnkiDroid-specific User Action integration is not implemented.

## Remaining product gaps

- **Image/Audio Components:** absent. Rich Content displays a complete field, while Anki remains responsible for processing its HTML and native media references. The generator does not add dedicated media components or manage media files.
- **Theme System:** Component Mode supports only the `editorial` theme.
- **Preview Engine:** no renderer emulates Anki conditions, filters, special fields, and `FrontSide` before installation.
- **Visual verification:** perform and record the manual Anki checks before claiming client-side acceptance.

## Outside the active product

Card-data validation or transformation, TSV/APKG export, note identity (`_note_id`/GUID), and media packaging are not part of the current package or CLI. Historical generated snapshots may remain in the workspace; they are artifacts, not supported commands.
