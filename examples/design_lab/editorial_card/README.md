# Editorial Design Lab — Vocabulary Starter composition

An isolated Component Mode test template for reviewing one complete Editorial card composition on Front and Back. It does not modify the production Editorial theme or existing templates.

The experiment replaces the earlier one-property font comparison with a whole-card treatment: a narrower reading column, Literata for the Term, open content sections, one selective mnemonic surface, and a quieter shared control pattern.

## 1. Generate

Run from the repository root:

```bash
python3 generator.py generate examples/design_lab/editorial_card/template.json --output /tmp/anki-editorial-design-lab
```

## 2. Apply the experimental composition

Append the isolated design layer to the generated stylesheet:

```bash
cat examples/design_lab/editorial_card/vocabulary-starter.css >> "/tmp/anki-editorial-design-lab/Editorial Design Lab/styling.css"
```

Then install `front.html`, `back.html`, and the updated `styling.css` using the generated `INSTALL.txt`.

Create a separate Basic note type named `ATG Editorial Design Lab`. Do not install this experiment over the regular Vocabulary Starter note type. The extra CSS is intentionally scoped to the Component Mode Front/Back roots and should only be installed with this separate test note type.

## 3. Fields and sample values

Create these fields exactly:

1. `Term`
2. `Definitions`
3. `Examples`
4. `Mnemonics`
5. `Hints`
6. `POS`
7. `CEFR`
8. `DecisionMedia`

Use one note with the following values.

### Term

```text
die Entscheidung
```

### Definitions

```text
Eine Wahl zwischen zwei oder mehreren Möglichkeiten. | Das Ergebnis eines bewussten Abwägens verschiedener Optionen. | Ein Beschluss darüber, wie weiter vorgegangen wird.
```

### Examples

The first item uses an HTML audio player; the second uses Anki's native sound marker; the third is plain prose. The first example is intentionally long enough to test line wrapping and navigation.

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

## 4. Add the audio file

Add a media file named exactly `entscheidung.mp3` to the Anki collection.

You can reuse the sample and attribution documented in [the universal test bench](../../test_bench/README.md#3-audio-file): [Wikimedia Commons source file](https://commons.wikimedia.org/wiki/File:De-Entscheidung.ogg), recorded by Jeuwre, CC BY-SA 4.0; the test-bench README links Wikimedia's MP3 transcode.

HTML `<audio>` players and Anki's native `[sound:...]` marker are different playback paths. The custom `audio.replay` action controls visible HTML audio; tap Anki's native replay control directly.

## 5. What the composition is trying to achieve

### Front

- Metadata is compact and secondary.
- The German Term is the main visual anchor, using `"Literata", Georgia, "Times New Roman", serif`.
- Hint is a compact, clearly interactive control with a minimum 44px touch target, not a full-width panel.

### Back

- The repeated Term is smaller but uses the same typographic voice.
- Meaning is open reading text with a quiet semantic edge, not a framed card.
- Example reads as prose. Its label is hidden intentionally, but its step controls remain visible.
- Memory cue gets one soft surface. The inner dashed frame is removed.
- Media & audio stays open, separated by whitespace and a divider rather than another card.

Across both sides, the design uses a narrower reading column, consistent section rhythm, restrained controls, and existing semantic color tokens. Night Mode is inherited through those tokens.

## 6. Focused review in Anki

Keep this to one review of the complete card, rather than a broad project QA pass.

1. **Front composition:** check the metadata-to-Term hierarchy, Term wrapping, and the compact Hint control.
2. **Back composition:** check that Meaning and Example read like content rather than separate cards; Memory cue has exactly one soft surface; Media & audio is not boxed in.
3. **Repeatable controls:** use Definition and Example step navigation. Example has `show_label: false`; its controls must remain reachable without an empty heading area.
4. **Navigation:** User Actions 2/3 (or Shift+ArrowUp/Down) move between sections. User Actions 4/5 (or ArrowLeft/ArrowRight) move through the active list. Confirm the active-section marker remains visible.
5. **Hint:** tap through all levels, including the placeholder and final level.
6. **Audio:** test User Action 1 / `r` with the HTML audio example visible, then tap the native Anki sound control directly.
7. **Responsive and Night Mode:** review the same Front and Back at desktop width and on a narrow phone, in Light and Night Mode. Pay special attention to long German text, list controls, and the mnemonic surface.

### Existing User Action mapping (do not change)

| Action | Meaning |
|---|---|
| 1 | Replay visible HTML audio |
| 2 | Previous card section |
| 3 | Next card section |
| 4 | Previous item in active repeatable list |
| 5 | Next item in active repeatable list |
| 6 | Toggle Diagnostics |

The experiment reuses the established mappings and changes no runtime behavior.

## 7. Scope

- This is a whole-card design concept for Vocabulary Starter, not the final shared Editorial theme.
- The stylesheet is an extra layer used only by this isolated test note type; it does not change packaged theme assets.
- No schema, field parsing, component behavior, runtime, User Action mapping, or production CSS is changed.
- Literata is not bundled. If it is unavailable on a device, the configured Georgia/Times fallbacks are used.
- Rich Content/media, Collection, Categorize, and Sequence still need their own representative compositions before the shared design system is finalized.
