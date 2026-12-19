# Editorial Back Concepts — A/B comparison

Two alternative Back compositions for the same Vocabulary Starter note. Both use the same fields, content order, Front, components, interactions, and media. Only the visual organization of Back differs.

The purpose is to compare two distinct structures, not to decide a final production theme yet.

## Concepts

### A — Editorial Dictionary

A continuous, typography-led dictionary entry.

- Meaning is open text, with no component card.
- In context is open prose, separated by a quiet rule.
- The only prominent soft surface is Memory cue.
- Media & audio stays open as supporting reference material.
- Section labels and their controls share one row.

### B — Study Sheet

A more structured study sheet.

- Meaning and In context form one connected, softly framed primary-answer surface.
- They are not two separate cards: the boundary is shared and the sections remain visually connected.
- Memory cue is supplementary, using a restrained side marker rather than another panel.
- Media & audio remains open below the primary answer.
- Section labels and their controls share one row.

Both variants use the same Literata Term, metadata, type scale, data, and low-emphasis controls. This isolates the main comparison: open article versus one grouped core-answer surface.

## 1. Generate both variants

From the repository root:

```bash
python3 generator.py generate-all examples/design_lab/back_concepts --output /tmp/anki-back-concepts
```

Append both concept layers to the generated combined stylesheet:

```bash
cat examples/design_lab/back_concepts/editorial_dictionary/editorial-dictionary.css \
    examples/design_lab/back_concepts/study_sheet/study-sheet.css \
    >> /tmp/anki-back-concepts/combined.css
```

The two CSS layers target separate generated card-scope classes. They can therefore coexist safely in one note type's shared Styling field.

## 2. Install both Card Types under one note type

Create a separate Anki note type named `ATG Editorial Back Concepts` from Basic. Do not use or overwrite the normal Vocabulary Starter note type.

Create these fields exactly:

1. `Term`
2. `Definitions`
3. `Examples`
4. `Mnemonics`
5. `Hints`
6. `POS`
7. `CEFR`
8. `DecisionMedia`

In the Cards… editor, create two Card Types:

| Card Type | Front Template | Back Template |
|---|---|---|
| Editorial Dictionary A | `editorial_dictionary/Editorial Dictionary A/front.html` | `editorial_dictionary/Editorial Dictionary A/back.html` |
| Study Sheet B | `study_sheet/Study Sheet B/front.html` | `study_sheet/Study Sheet B/back.html` |

Paste `/tmp/anki-back-concepts/combined.css` into the Styling field for this isolated note type. Do not install either individual `styling.css` in addition to `combined.css`.

Both Card Types share the same fields and Front prompt. One test note will therefore produce two cards with identical Fronts and different Back concepts. This makes the visual comparison use exactly the same note data.

## 3. Use one identical test note

Use these values for the single note.

### Term

```text
die Entscheidung
```

### Definitions

```text
Eine Wahl zwischen zwei oder mehreren Möglichkeiten. | Das Ergebnis eines bewussten Abwägens verschiedener Optionen. | Ein Beschluss darüber, wie weiter vorgegangen wird.
```

### Examples

```html
<p><strong>Nach langem Überlegen und dem Vergleich aller Möglichkeiten</strong> traf sie schließlich eine Entscheidung.</p><audio controls preload="none" src="entscheidung.mp3"></audio> |
<p>Wir müssen heute eine Entscheidung treffen.</p> [sound:entscheidung.mp3] |
<p>Diese Entscheidung hat weitreichende Folgen für das ganze Team.</p>
```

### Mnemonics

```text
entscheiden → die Entscheidung: the ending -ung often forms a feminine noun. | Imagine a fork in the road: compare the paths, then make a Entscheidung.
```

### Hints

```text
d__ E___________ | eine Wahl zwischen mehreren Möglichkeiten | das Ergebnis, wenn man Optionen sorgfältig abwägt
```

### POS

```text
Substantiv · feminin
```

### CEFR

```text
B1
```

### DecisionMedia

```html
<h3>Eine schwierige Wahl</h3>
<p>Mehrere Möglichkeiten liegen vor dir. Vergleiche ihre Folgen und wähle bewusst.</p>
<p><audio controls preload="none" src="entscheidung.mp3"></audio></p>
<p>Native Anki audio: [sound:entscheidung.mp3]</p>
```

Add the `entscheidung.mp3` file to Anki's media collection as described in the [Editorial Design Lab README](../editorial_card/README.md#4-add-the-audio-file). Audio behavior is not the subject of this A/B comparison; it is present so the same rich content remains represented in both variants.

## 4. What to compare

Keep the Front identical. Compare the Back of each Card Type.

1. **Overall completeness:** does the Back feel like one intentionally composed dictionary entry or study sheet, rather than a stack of independent components?
2. **Meaning and In context:** is the relationship between the explanation and usage example clear? Is the reading flow natural?
3. **Supplementary material:** does Memory cue feel secondary without being hidden? Does Media & audio remain discoverable without competing with the answer?
4. **Control rail:** `‹ 1 / 3 ›` and `Show more` must stay in the same header row as the corresponding section label, right-aligned and visually quiet. There must be no separate empty control row. Each control still has a minimum 44px touch target.
5. **Active section:** the Back indicator must appear on the active component. Use User Actions 2/3 or Shift+ArrowUp/Down to move between sections and confirm the marker follows. User Actions 4/5 or ArrowLeft/ArrowRight move within the active list / expand the active list without changing the active section.
6. **Responsive:** inspect the same Back at desktop width and on a narrow phone. Long German text must wrap naturally and the heading/control row must remain usable.
7. **Night Mode:** check the grouped surface in B, the Memory cue treatment in A, and the muted control colors in both.

### Existing User Action mapping (unchanged)

| Action | Meaning |
|---|---|
| 1 | Replay visible HTML audio |
| 2 | Previous card section |
| 3 | Next card section |
| 4 | Previous item in active repeatable list |
| 5 | Next item in active repeatable list |
| 6 | Toggle Diagnostics |

## 5. Design decision

Do not choose a winner based only on which screenshot looks more decorative.

- Choose **A** if the open editorial flow feels clearer, calmer, and more trustworthy.
- Choose **B** if the connected Meaning + In context surface makes the Back feel more complete and easier to scan without feeling like another stack of cards.
- If neither feels right, identify the structural reason before making another CSS pass.

No production theme or runtime code is changed by this experiment. Once one composition is approved, its transferable rules can inform the shared design foundation; the experimental CSS should not be copied wholesale into production.
