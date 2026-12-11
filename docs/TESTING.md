# Testing and manual QA

## Automated checks

From the repository root:

```bash
python3 -m unittest -v
python3 generator.py --help
python3 generator.py generate examples/component_mode/template.json --output /tmp/anki-template-generator-check
git diff --check
```

The unit suite covers both generation modes and the shared renderer. Some renderer and Interaction Layer checks run generated JavaScript under Node; those tests skip if Node is not installed. `--help` should list only `generate` as a CLI command. Generation should create `Vocabulary Starter/front.html`, `back.html`, `styling.css`, `INSTALL.txt`, and the bundled `javascript.js` under the requested output root.

These checks do not run Anki's template engine and do not count as visual QA.

## Manual Anki Desktop check

Use a separate Anki profile. Record the Anki Desktop version and OS.

1. Generate the example with the command above.
2. Create a test note type and add fields in the generated `INSTALL.txt` order: `Term`, `Definitions`, `Examples`, `Mnemonics`, `POS`, `CEFR`.
3. In the Cards editor, copy the contents of `front.html`, `back.html`, and `styling.css` into their corresponding slots. Do not install `javascript.js` separately; JavaScript is embedded in the HTML.
4. Add a note with these values:

   - `Term`: `abandon`
   - `Definitions`: `to leave behind | to give up completely | a third definition`
   - `Examples`: `<em>She abandoned the plan.</em> | They abandoned the old house. | The team abandoned the project. | A fourth example.`
   - `Mnemonics`: `Think of a band on the run. | Imagine leaving a banner behind.`
   - `POS`: `verb`
   - `CEFR`: `B2`

5. On Front, check the Header and primary term. On Back, check that Header is not duplicated and Term appears once as compact primary context.
6. Confirm the three repeatable lists work independently. Definitions and Mnemonics initially show one value with `Show more` below the list; Examples show one value with `N / Total` navigation in the Examples title row. Check arrows, disabled states at both ends, mouse and keyboard navigation, and that moving one list does not change another.
7. Check the `Examples` HTML item renders italic text. Switch Anki to Night Mode and check contrast, title/navigation wrapping, and a narrow/mobile-sized window without clipping.
8. Temporarily test `display.mode` values `all`, `limit` (with a positive `limit`), `expand`, and `step`. Compare Back Context values `none`, `primary`, and `full`; check empty fields and FrontSide behavior.
9. If validating interactions on a client with a keyboard, check key bindings and host shortcut conflicts. In AnkiMobile, configure User Actions in the app and check the configured slots. These client checks are not covered by the unit suite.

Record the client version, OS, steps completed, and any rendering/interaction differences. Until this procedure is performed, visual and client-specific status remains unverified.
