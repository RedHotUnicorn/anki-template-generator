# Universal test note

This fixture is designed for one reusable test card. It combines the fields used by the current examples, so you can keep one note in a test deck and install each generated Basic template into the same test note type one after another.

It is deliberately a **data fixture**, not another template configuration: it tests the real example templates without changing their layout or behavior.

## 1. Create one Basic note type

Create a Basic note type named `ATG Test Bench`. Rename its default fields:

- `Front` → `Term`
- `Back` → `Definitions`

Then add the remaining fields below, keeping the names exactly as written. The complete field list is:

1. `Term`
2. `Definitions`
3. `Examples`
4. `Mnemonics`
5. `Hints`
6. `POS`
7. `CEFR`
8. `DecisionMedia`
9. `AnswerRegex`
10. `Questions`
11. `Explanation`
12. `Question`
13. `Choices`
14. `Clauses`
15. `LocalExamples`
16. `LocalChoices`
17. `CardConfig`

Create one note with the values below. Each heading is the exact Anki field name; copy the contents of its fenced block into that field.

## 2. Field values

### `Term`

```text
die Entscheidung
```

### `Definitions`

```text
Eine Wahl zwischen zwei oder mehreren Möglichkeiten. | Das Ergebnis eines bewussten Abwägens verschiedener Optionen. | Ein Beschluss darüber, wie weiter vorgegangen wird.
```

### `Examples`

The first item uses an HTML audio player, the second uses Anki's native sound marker, and the third is plain text. This lets you compare the three cases while navigating the list.

```html
<p><strong>Nach langem Überlegen</strong> traf sie eine Entscheidung.</p><audio controls preload="none" src="entscheidung.mp3"></audio> |
<p>Wir müssen heute eine Entscheidung treffen.</p> [sound:entscheidung.mp3] |
<p>Diese Entscheidung hat weitreichende Folgen.</p>
```

### `Mnemonics`

```text
entscheiden → die Entscheidung: the ending -ung often forms a feminine noun. | Imagine a fork in the road: compare the paths, then make a Entscheidung.
```

### `Hints`

```text
d__ E___________ | eine Wahl zwischen mehreren Möglichkeiten | das Ergebnis, wenn man Optionen sorgfältig abwägt
```

### `POS`

```text
Substantiv · feminin
```

### `CEFR`

```text
B1
```

### `DecisionMedia`

```html
<h3>Eine schwierige Wahl</h3>
<p>Mehrere Möglichkeiten liegen vor dir. Vergleiche ihre Folgen und wähle bewusst.</p>
<p><audio controls preload="none" src="entscheidung.mp3"></audio></p>
```

### `AnswerRegex`

The pattern accepts both `Entscheidung` and `die Entscheidung`, with any letter case.

```text
/(die\s+)?Entscheidung/i
```

### `Questions`

```text
Wie heißt „decision“ auf Deutsch? | Welches Substantiv passt zu „eine Wahl zwischen mehreren Möglichkeiten“?
```

### `Explanation`

This field tests whole-field Rich Content and Anki's native `[sound:...]` marker.

```html
<h2>Entscheidungsfindung</h2>
<p>Eine <strong>Entscheidung</strong> ist das Ergebnis, wenn wir mehrere Möglichkeiten vergleichen und eine davon auswählen.</p>
<blockquote>Nach langem Überlegen traf sie die richtige Entscheidung.</blockquote>
<p><em>Hörbeispiel:</em> [sound:entscheidung.mp3]</p>
```

### `Question`

The same prompt works for both collection examples.

```text
Wie läuft eine durchdachte Entscheidung ab?
```

### `Choices`

```text
| true ~ Ziele und Kriterien vor dem Vergleich klären
| true ~ Vor- und Nachteile der Möglichkeiten abwägen
| false ~ Die erste Möglichkeit ungeprüft wählen
| true ~ Folgen und mögliche Risiken berücksichtigen
| false ~ Relevante Informationen grundsätzlich ignorieren
| true ~ Umsetzung und Ergebnis später überprüfen
| false ~ Die Auswahl ausschließlich dem Zufall überlassen
| false ~ Alle Alternativen vermeiden
```

### `Clauses`

The SQL-order example uses a generic numeric position column, so this test data uses the stages of a decision-making process instead of SQL clauses.

```text
| 1 ~ Ziel und Problem klären
| 2 ~ Informationen sammeln
| 3 ~ Kriterien festlegen
| 4 ~ Alternativen entwickeln
| 5 ~ Vor- und Nachteile abwägen
| 6 ~ Entscheidung treffen
| 7 ~ Umsetzung planen
| 8 ~ Ergebnis überprüfen
```

### `LocalExamples`

```html
<p>Ziele und Kriterien vor dem Vergleich klären.</p> ~~ <p>Vor- und Nachteile der Möglichkeiten abwägen.</p> ~~ <p>Folgen und mögliche Risiken berücksichtigen.</p>
```

### `LocalChoices`

```text
# true :: Ziele und Kriterien vor dem Vergleich klären
# true :: Vor- und Nachteile der Möglichkeiten abwägen
# true :: Folgen und mögliche Risiken berücksichtigen
# false :: Die Auswahl ausschließlich dem Zufall überlassen
# false :: Alle Alternativen vermeiden
```

### `CardConfig`

```json
{
  "fields": {
    "Term": {"font_size": "medium", "show_label": true},
    "Examples": {"show_label": true},
    "Definitions": {"show_label": true},
    "LocalExamples": {"separator": "~~", "show_label": true},
    "LocalChoices": {"row_separator": "\\n#", "column_separator": "::", "show_label": true}
  }
}
```

## 3. Audio file

Download the MP3 rendition of the short German pronunciation sample:

[Download Entscheidung.mp3](https://upload.wikimedia.org/wikipedia/commons/transcoded/0/0e/De-Entscheidung.ogg/De-Entscheidung.ogg.mp3)

Add it to the Anki collection's media so the exact filename is `entscheidung.mp3`. Both the HTML `<audio>` elements and the native Anki sound marker refer to that filename.

**Attribution:** “De-Entscheidung.ogg”, recorded by Jeuwre, via Wikimedia Commons; licensed under [Creative Commons Attribution-ShareAlike 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The linked MP3 is Wikimedia's transcoded version of that recording. See the [original file page](https://commons.wikimedia.org/wiki/File:De-Entscheidung.ogg) for source and license details.

The fixture intentionally places both audio formats in a repeatable field and native Anki audio in whole-field Rich Content:

- `<audio controls src="entscheidung.mp3">` appears in the first Examples item and in DecisionMedia. The `audio.replay` action targets HTML audio elements.
- `[sound:entscheidung.mp3]` appears in the second Examples item and in Explanation. Tap the native Anki sound button directly when it is shown. Its behavior after the repeatable renderer dynamically rebuilds an item is an exploratory client test, not a guaranteed feature; the `audio.replay` action does not promise to control Anki's native sound buttons.

## 4. Use the same note with the Basic examples

Generate the bundles once:

```bash
python3 generator.py generate-all examples --output /tmp/anki-template-bundles
```

For each Basic example below, install its generated `front.html` and `back.html` into a separate Card Type under the same `ATG Test Bench` note type. Since the bundles were created by `generate-all`, paste the output-root `combined.css` into the note type's shared Styling field once; do not replace it or append each individual stylesheet again. The per-bundle `styling.css` files remain available for standalone installs or separate note types. The note and its field values stay unchanged; only the installed Card Type changes. Follow the generated bundle's `INSTALL.txt`.

| Example | Fields exercised |
| --- | --- |
| `component_mode` — Vocabulary Starter | Term, Definitions, Examples, Mnemonics, Hints, POS, CEFR, DecisionMedia |
| `audio_list` — HTML Audio Examples | Term, Examples |
| `hint` — Hint Example | Term, Hints |
| `regex_input` — Regex Input Example | AnswerRegex, Questions, Term |
| `rich_content` — Rich Content Example | Term, Explanation |
| `collections/choices` — Structured Choices | Question, Choices |
| `collections/sql-order` — SQL Clause Order | Question, Clauses |
| `local_config` — Local Card Config | Term, LocalExamples, LocalChoices, CardConfig |

Fields not used by the currently installed template are simply ignored. This lets one note exercise all seven Basic examples without repeatedly creating or editing notes.

## 5. Cloze is the one exception

Anki's native `{{cloze:Text}}` filter requires a Cloze note type. It cannot be tested by installing the Cloze example into the Basic `ATG Test Bench` note type.

Create one separate Cloze note type/note with a field named `Text` and use:

### `Text`

```text
Nach gründlichem Abwägen traf sie eine {{c1::Entscheidung}}.
```

Install `examples/cloze` into that Cloze note type. This is the only separate note required by the current example set.

## 6. What this fixture does not do

- It does not import Markdown into Anki automatically; copy each fenced value into the matching field once.
- It does not install templates automatically. Replace the three template sections for each Basic example as described above.
- It does not replace the individual example READMEs, which explain the behavior specific to each component.
- A single Basic note is enough for the seven Basic examples. Cloze needs its own Cloze note because of Anki's note-type requirement.
