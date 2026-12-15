# Product

## Purpose

Anki Template Generator creates the visual template files for an Anki note type: Front Template, Back Template, Styling, and an installation guide. Users decide what fields their notes contain and provide their own note content in Anki.

The product saves users from hand-authoring template HTML and CSS. It does not author vocabulary, facts, or other learning material.

## User scenarios

1. **Compose from components.** A user names Anki fields and arranges supported components on Front and Back in JSON. The generator infers the field list and emits a ready-to-install template bundle.
2. **Display a complete rich field.** A user places one Anki field containing text and user-authored HTML on Front or Back. For example, `{"type": "rich_content", "field": "Explanation", "label": "Explanation"}` displays that complete field. Anki handles its normal field substitutions, including its own media references; the generator only adds a component wrapper.
3. **Author HTML directly.** A user supplies their own Front, Back, CSS, and optional JavaScript. The generator checks template references and packages those resources.
4. **Display structured rows from one field.** A user edits a small delimited table directly in Anki, declares typed columns in the template, then selects and orders rows independently from their presentation mode. The same collection can show choices on Front and reveal correctness or a sorted order on Back.
5. **Add simple interactions.** In Component Mode a user maps keyboard keys or AnkiMobile User Actions to registered component actions, built-in actions, or functions in their own JavaScript.
6. **Reveal progressive hints.** A Hint component reveals delimited text levels from a field, starting with a placeholder and showing a level counter.

## Product boundaries

Included:

- Component Mode and Custom HTML Mode.
- The `rich_content` Component Mode renderer, which displays a whole user-authored Anki field without parsing or transforming its contents.
- The `hint` Component Mode renderer, which progressively reveals plain-text field values with `stop` or `cycle` behavior.
- Generation of HTML, CSS, optional/bundled JavaScript, and install instructions.
- Validation of template configuration and referenced Anki fields.
- Runtime rendering of independent repeatable lists as Anki HTML and typed delimited collections as structured text in the card WebView.
- Collection selection by all/random/balanced/all-correct strategies, Front/Back selection restoration, and typed column sorting.
- Component Mode schema version 3, with independent ordered Front and Back compositions; a component appears on a side only when configured in that side's array.

Excluded from the active product:

- Creating, validating, or transforming note content.
- Importing notes or generating TSV/APKG decks.
- Generating GUIDs, note identities, or media packages.
- Dedicated Image/Audio Components or media-file processing and management.
- Related repeatable groups, matching values across fields by index, or authoring card content with AI.

## Client boundary

The generator can validate and emit templates without running Anki's renderer. Actual rendering, WebView JavaScript, keyboard events, AnkiMobile User Actions, Night Mode appearance, and responsive appearance depend on the target Anki client and still require manual verification there. See [Testing](TESTING.md) and [Status](STATUS.md).
