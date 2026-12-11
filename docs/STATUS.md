# Implementation status

Status is based on the current source, unit tests, and `examples/component_mode/`. An automated test proves code behavior in its test environment; it does not prove that the same behavior has been visually accepted in Anki Desktop or works identically in every Anki client.

## Implemented

- CLI `generate` for Component Mode and Custom HTML Mode.
- Component types `term`, `definition_list`, `example_list`, and `mnemonic`; inferred field list; Header; Back Context.
- Repeatable independent field rendering with delimiter escaping, whitespace trimming, empty-item omission, `text`/`html`, `all`, `limit`, `expand`, and `step`.
- Compatibility for the existing hide/overflow/count display attributes.
- Component Mode keyboard actions, registered list actions, built-ins, `customActions`, and AnkiMobile `userJs1`–`userJs8` bridges.
- Repeat-safe event setup through `bindOnce`, processed-element markers, and per-element action registrations.
- Custom HTML field/resource validation, supported Anki template syntax checks, JavaScript bundling, and repeatable renderer opt-in.
- Responsive editorial CSS and Night Mode selectors.
- Generated example source: `examples/component_mode/template.json` and `examples/component_mode/javascript.js`; current bundle: `examples/generated/Vocabulary Starter/`.

## Automated coverage

The current `test_generator.py` suite has 20 tests covering Component Mode generation and validation, Custom HTML validation and bundling, list modes and item parsing in Node, and Interaction Layer initialization/actions in Node. Node-dependent tests skip when Node is unavailable. Test results are recorded by the run described in the current task; this document does not imply a permanent pass for future revisions.

## Not confirmed in Anki clients

Manual visual/functional acceptance in Anki Desktop has not been recorded. The current unit tests do not establish:

- final Front/Back composition, line wrapping, spacing, or mobile readability in Anki;
- Night Mode visual contrast in the actual client;
- behavior of JavaScript and `FrontSide` during card flips or WebView reuse in every supported Anki version;
- keyboard event availability or conflicts with Anki shortcuts on a given device;
- actual AnkiMobile User Action setup and dispatch.

AnkiDroid-specific User Action integration is not implemented. See [Testing](TESTING.md) for a manual QA procedure.

## Remaining product gaps

- **Theme System:** only the `editorial` visual system is accepted by Component Mode.
- **Preview Engine:** no renderer emulates Anki's conditions, filters, special fields, and `FrontSide` before installation.
- **Visual verification:** perform and record the manual Anki Desktop checks before claiming client-side acceptance.

## Removed from the active product

Card-data validation/transformation, TSV and APKG export, `genanki`, note identity (`_note_id`/GUID), and media packaging are not present in the current CLI or generator module. Historical generated snapshots may remain in the workspace; they are artifacts, not supported commands.
