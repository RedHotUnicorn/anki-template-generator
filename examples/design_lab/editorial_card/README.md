# Concept A — Anki implementation prototype

An isolated, generated Anki card that translates the approved **Lexicographic Entry** composition into the existing Component Mode components. It uses no new component, schema option, runtime, or production Editorial CSS.

This sample deliberately puts a complete German sentence in `Term`. The Front treats it as readable prose; the Back repeats it as a compact identity anchor before the meaning.

## 1. Generate the card

Run from the repository root:

```bash
python3 generator.py generate examples/design_lab/editorial_card/template.json --output /tmp/anki-concept-a
```

Append the isolated design layer:

```bash
cat examples/design_lab/editorial_card/vocabulary-starter.css >> "/tmp/anki-concept-a/Concept A Anki Prototype/styling.css"
```

Install `front.html`, `back.html`, and the updated `styling.css` using the generated `INSTALL.txt`.

Create a separate Basic note type named **ATG Concept A Prototype**. Do not install this experiment over an existing note type.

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
<p>Die Konstruktion „Obwohl …, wurde mir … bewusst“ verbindet einen Gegensatz mit einer verspäteten Erkenntnis.</p>
```

## 3. What this iteration changes

- Back is one continuous reading surface; Definition, Example, Memory cue, and Additional material are no longer white cards.
- A thin top rule separates each section. Its optional label, field title, and repeatable navigation sit below the rule in one compact heading row.
- Existing `label` / `show_label` behavior remains the configuration mechanism; no schema or renderer changes are introduced.
- Front Hint fills the available reading width and keeps its reveal count aligned at the far edge.
- Definition and Example content use readable serif prose. Mnemonic and Rich Content continue in the same open flow.
- The active-section marker and existing User Action mappings remain intact.

## 4. Focused review in Anki

Keep the review to this one card and the exact behavior being prototyped:

1. **Front:** the long Term wraps naturally. The Hint control spans the available content width; reveal both hint levels.
2. **Back:** there are no separate white component panels. Each present section begins with a thin rule, followed by its heading and controls.
3. **Optional labels:** verify a section with `show_label: false` keeps its navigation usable without an empty label area.
4. **Repeatable content:** Definition and Example lists have independent step navigation. Memory cue starts with one item and can expand.
5. **Navigation:** User Actions 2/3 move between sections; 4/5 move through the active list. Confirm the active-section marker remains visible.
6. **Responsive:** check the same Front and Back on desktop and a narrow phone. Look for clipped text, controls colliding with long labels, and horizontal overflow.
7. **Night Mode:** make one spot check that text, dividers, and controls remain readable.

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
