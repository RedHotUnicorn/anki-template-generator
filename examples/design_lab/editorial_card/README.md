# Concept A — Anki implementation prototype

An isolated, generated Anki card that translates the approved **Lexicographic Entry** composition into the existing Component Mode components. It uses no new component, schema option, runtime, or production Editorial CSS.

This sample deliberately puts a complete German sentence in `Term`. The Front treats it as readable prose; the Back repeats it as a compact identity anchor before the meaning.

## 1. Use the existing generation workflow

From the repository root, run the usual batch generation:

```bash
python3 generator.py generate-all examples
```

The normal output is `.generated/`; it contains each template bundle and the shared `combined.css`.

In the target Anki note type's shared **Styling** field:

1. Paste the generated `.generated/combined.css` as usual.
2. Append the contents of `examples/design_lab/editorial_card/vocabulary-starter.css` **after the combined CSS**, at the very end.

Do not append this bundle's individual `styling.css` again on top of `combined.css`: its generated theme CSS is already included in the combined file. Keep this overlay last so its scoped design rules take precedence over the shared theme styles. It targets only the generated scope class for the current `template.json`; other bundles in `combined.css` are not restyled.

Use the generated Front and Back templates for the **Concept A Anki Prototype** card type. Keep it in the isolated test note type; do not install it over the regular Vocabulary Starter note type.

## 2. Create these Anki fields

Create the fields with these exact names:

1. `Term`
2. `Definitions`
3. `Examples`
4. `Mnemonics`
5. `Hints`
6. `POS`
7. `CEFR`
8. `DecisionMedia`

Add one note using the following sample values.

### Term

```text
Obwohl ich mich seit Wochen auf den Umzug vorbereitet hatte, wurde mir erst am letzten Abend bewusst, wie viele Dinge noch erledigt werden mussten.
```

### Definitions

```text
Erst sehr spät wurde mir klar, dass noch mehrere Aufgaben offen waren. | Erst am Ende bemerkte ich, wie viel noch zu erledigen war.
```

### Examples

```text
Erst kurz vor dem Termin wurde mir bewusst, dass ich das Formular noch abschicken musste. | Mir wurde erst nach dem Gespräch klar, welche Folgen die Entscheidung haben könnte.
```

### Mnemonics

```text
erst am letzten Abend = only at the very last moment. | bewusst werden = to become aware; to realize.
```

### Hints

```text
Was wurde erst am letzten Abend deutlich? | Ich hatte unterschätzt, wie viel noch zu tun war.
```

### POS

```text
Konzessivsatz
```

### CEFR

```text
B2
```

### DecisionMedia

```html
<h3>Eine schwierige Wahl</h3>
<p>Mehrere Möglichkeiten liegen vor dir. Vergleiche ihre Folgen und wähle bewusst.</p>
<p><audio controls preload="none" src="entscheidung.mp3"></audio></p>
<p>[sound:entscheidung.mp3]</p>
```

## 3. What this iteration changes

- All Back information sections use the same vertical rhythm and one horizontal divider above the section.
- The role label and optional field title stay together on the left below the divider.
- The right side of that row is reserved for controls only: step navigation or `Show more`. A field title never moves to the right when a section has no controls.
- `Additional material` follows the same left-aligned heading rule.
- The active Back section receives a subtle full-section tint bounded by horizontal dividers; the permanent-looking vertical rail is removed.
- Repeated margins between section, heading, list, and rich content are reduced without changing component behavior.
- Front Hint remains full-width.
- Existing semantic tokens provide the Light/Night Mode color pairing; no new theme token is introduced.

## 4. Focused review in Anki

Keep the review to this one card and the exact behavior being prototyped:

1. **Back heading rows:** Definition, Example, and Memory cue have their labels on the left and controls on the right. Additional material stays on the left; no field title appears at the far right.
2. **Active section:** use User Actions 2/3 to move the active state. The whole section should receive a very subtle tint bounded by horizontal lines, with no vertical stripe.
3. **Spacing:** check the distance from divider to heading, heading to content, between sections, and around audio/Rich Content. The card should feel continuous rather than compressed.
4. **Front:** the long Term wraps naturally. Hint spans the available content width; reveal both hint levels.
5. **Repeatable content:** Definition and Example lists have independent step navigation. Memory cue starts with one item and can expand.
6. **Responsive:** check the same Front and Back on desktop and a narrow phone. Labels may wrap, but controls remain on the right without overlap or horizontal scrolling.
7. **Night Mode:** confirm the active tint, dividers, and text remain subtle and readable.

### Existing User Action mapping (unchanged)

| Action | Meaning |
|---|---|
| 1 | Replay visible HTML audio |
| 2 | Previous card section |
| 3 | Next card section |
| 4 | Previous item in active repeatable list |
| 5 | Next item in active repeatable list |
| 6 | Toggle Diagnostics |

## 5. Scope and limitations

- The template uses the existing Component Mode v3 schema and existing components only.
- The CSS is an appended, isolated design layer for this test note type; it does not change packaged Editorial theme assets.
- The sample is intentionally sentence-length. It does not establish automatic font-size selection for a mix of very short and very long Term values in the same note type.
- No Anki client rendering has been verified by this PR. The owner review in Anki is the acceptance check for the visual prototype.
