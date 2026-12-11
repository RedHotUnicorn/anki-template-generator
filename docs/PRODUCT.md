# Product

## Purpose

Anki Template Generator creates the visual template files for an Anki note type: Front Template, Back Template, Styling, and an installation guide. Users decide what fields their notes contain and provide their own note content in Anki.

The product saves users from hand-authoring template HTML and CSS. It does not author vocabulary, facts, or other learning material.

## User scenarios

1. **Compose from components.** A user names Anki fields and arranges supported components on Front and Back in JSON. The generator infers the field list and emits a ready-to-install template bundle.
2. **Author HTML directly.** A user supplies their own Front, Back, CSS, and optional JavaScript. The generator checks template references and packages those resources.
3. **Display several values in one field.** A user stores a delimiter-separated independent list in one Anki field and chooses whether to show all values, cap the list, expand it, or step through it.
4. **Add simple interactions.** In Component Mode a user maps keyboard keys or AnkiMobile User Actions to registered component actions, built-in actions, or functions in their own JavaScript.

## Product boundaries

Included:

- Component Mode and Custom HTML Mode.
- Generation of HTML, CSS, optional/bundled JavaScript, and install instructions.
- Validation of template configuration and referenced Anki fields.
- Runtime rendering of independent repeatable lists in the card WebView.

Excluded from the active product:

- Creating, validating, or transforming note content.
- Importing notes or generating TSV/APKG decks.
- Generating GUIDs, note identities, or media packages.
- Related repeatable groups, matching values across fields by index, or authoring card content with AI.

## Client boundary

The generator can validate and emit templates without running Anki's renderer. Actual rendering, WebView JavaScript, keyboard events, AnkiMobile User Actions, Night Mode appearance, and responsive appearance depend on the target Anki client and still require manual verification there. See [Testing](TESTING.md) and [Status](STATUS.md).
