# Editorial Design Lab

An isolated Component Mode test template for the Visual Redesign phase. It does not modify the Editorial theme or existing examples.

The lab is deliberately focused on one real Vocabulary Starter card. It lets us compare two Term type treatments while checking the actual Anki interactions that were missing from the first static concept.

## What this tests

- **Term typography:** serif display vs refined system sans, both regular weight (not just bold vs normal).
- **Metadata:** compact POS/CEFR header.
- **Hint:** real progressive reveal control with the configured `cycle` behavior.
- **Definition and Example:** step navigation, including an Example list with `show_label: false`.
- **Mnemonic:** its existing distinct component treatment.
- **Rich Content:** user-authored HTML and audio.
- **Audio:** HTML `<audio controls>` and Anki-native `[sound:...]` are both present; they are different playback paths.
- **Active section:** the existing section marker and section navigation are retained.
- **Night Mode and narrow screens:** review the same generated card in both.

## 1. Generate

From the repository root:

```bash
python3 generator.py generate examples/design_lab/editorial_card/template.json --output /tmp/anki-editorial-design-lab
```

Install the generated `front.html`, `back.html`, and `styling.css` using the generated `INSTALL.txt`.

Create a separate Basic note type named `ATG Editorial Design Lab`. Do not install this experiment over your regular Vocabulary Starter note type.

## 2. Fields and sample values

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

## 3. Add the audio file

Add a media file named exactly `entscheidung.mp3` to the Anki collection.

You can reuse the sample and attribution already documented in [the universal test bench](../../test_bench/README.md#3-audio-file): [Wikimedia Commons source file](https://commons.wikimedia.org/wiki/File:De-Entscheidung.ogg), recorded by Jeuwre, CC BY-SA 4.0; the test-bench README links Wikimedia's MP3 transcode.

Important distinction:
- HTML `<audio>` players are controlled by the template's `audio.replay` action when visible.
- Anki's native `[sound:...]` marker renders Anki's own replay control. Tap that control directly. Do not expect the custom `audio.replay` action to drive native sound buttons.

## 4. Compare Term typography

Generate the bundle once. In Anki's Styling pane, append **one** of the following CSS snippets after the generated stylesheet. Review the card, then replace the snippet with the other one. Do not keep both active simultaneously.

### A — Ankite-inspired serif

```css
/* Editorial Design Lab — Term variant A */
.anki-component--term h1 {
  font-family: "Literata", Georgia, "Times New Roman", serif;
  font-weight: 400;
  letter-spacing: -0.035em;
}
```

This uses Literata if it is installed in Anki's media; otherwise it falls back to Georgia/Times. No font file is bundled by this experiment.

### B — refined system sans

```css
/* Editorial Design Lab — Term variant B */
.anki-component--term h1 {
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
  font-weight: 400;
  letter-spacing: -0.045em;
}
```

Both variants keep the existing responsive Term sizing and regular weight. The comparison is about typeface character and spacing, not a boldness toggle. If a font is unavailable on a platform, its fallback is part of the test.

## 5. Focused review in Anki

Keep this to the changed design questions; no need to rerun the full project QA matrix.

1. **Front / Term:** compare A and B on desktop and a narrow phone. Check the compound word, its line breaks, and whether it feels like the visual anchor without bold weight.
2. **Hint:** tap through all hint levels. Confirm the placeholder and reveal states look like a real control, not a decorative circle.
3. **Back / active section:** use User Actions 2/3 (or Shift+ArrowUp/Down) to move between sections. Confirm the active-section marker follows the section being navigated to and remains visible.
4. **Repeatable lists:** use Definition and Example step controls. Example has `show_label: false`; its navigation must remain available without leaving an empty heading/divider.
5. **Audio:** test the HTML player and native Anki replay button separately. Check User Action 1 / `r` with the HTML audio example visible, then tap the native sound control directly.
6. **Long content and mobile:** check the long first example, controls, and text wrapping at narrow width.
7. **Night Mode:** repeat the visual checks in Night Mode. Pay special attention to Hint, native replay, active-section marker, and subtle text/surface contrast.

### Existing User Action mapping (do not change)

| Action | Meaning |
|---|---|
| 1 | Replay visible HTML audio |
| 2 | Previous card section |
| 3 | Next card section |
| 4 | Previous item in active repeatable list |
| 5 | Next item in active repeatable list |
| 6 | Toggle Diagnostics |

The test intentionally reuses the established mappings. It introduces no new actions and changes no runtime behavior.

## 6. What this experiment does not decide

- It does not select a final Term font. Owner review decides whether A or B is the better direction.
- It does not change the Editorial theme, component styles, or existing templates.
- It does not replace the real Anki native audio control with a custom icon.
- It does not redesign the active-section behavior; it verifies that the indicator remains part of the visual system.
- It is not a full Rich Content, Collection, Categorize, or Sequence visual concept. Those remain separate representative layouts in the Visual Redesign plan.
