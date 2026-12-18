# Categorize Activity example

This Component Mode example demonstrates a many-to-many categorization exercise with a controller-friendly interface.

## Anki fields

Create these fields:

- `CityCategories`: required facts table with Source ID and Target ID.
- `Cities`: optional Source dimension mapping IDs to display values.
- `Categories`: optional Target dimension mapping IDs to display values.

- `CategoryDistractors`: optional extra Target choices, one ID per row.
- `CardConfig`: per-note override JSON; leave empty to use the template defaults.

Dimension rows support either `ID ~ short text` or `ID ~ short text ~ rich HTML`. The ID and short text are required; the third part is optional. When rich HTML is present, Activity renders it instead of the short text in questions, choices, and results. The short text remains available as the accessible label and as a fallback when rich is absent. Only the first two `~` separators are structural, so further `~` characters belong to the rich part.

Example values:

```text
CityCategories:
| berlin ~ germany
| berlin ~ europe
| munich ~ germany
| munich ~ bavaria
| munich ~ europe
| paris ~ france
| paris ~ europe

Cities:
| berlin ~ Berlin
| munich ~ Munich
| paris ~ Paris

Categories:
| germany ~ Germany
| europe ~ Europe
| bavaria ~ Bavaria
| france ~ France
| spain ~ Spain

CategoryDistractors:
| spain
```

A rich row can look like `| germany ~ Germany ~ <img src="germany.png" alt="Germany">`; make sure the referenced image already exists in Anki's media collection.

Berlin belongs to Germany and Europe; Munich belongs to Germany, Bavaria, and Europe; Paris belongs to France and Europe. The Europe choice is reusable across questions. Selecting a choice does not remove it from the pool.

## Front interaction

The Front shows one question, the selected choices for that question, and the complete answer pool. Tap a choice to turn its association on or off. The same choice can be selected for multiple questions, and one question can have multiple choices.

The Overview button shows all current assignments. Tap a question row to return to editing that question, or use the Overview button again to return to the previously active question. Switching views does not discard answers.

The Back restores the same attempt and displays all assignments with correctness, missing choices, and extra choices. The first result card is focused initially; the same Up/Down actions move that focus through the result cards, and the subtle green marker follows the focused card rather than highlighting the whole Activity component.

The template's selection algorithm can be overridden for an individual note through `CardConfig`, using the Activity ID `city_categories`:

```json
{
  "components": {
    "city_categories": {
      "selection": {
        "mode": "random",
        "count": 2
      }
    }
  }
}
```

Leave `CardConfig` empty for the default (all questions). Activity supports `all`, `random`, and `balanced`; its local `selection` object can also override `count`, `min_per_group`, `shuffle_items`, and `shuffle_groups`. Unspecified options inherit the template values.

## 8BitDo Micro / Anki User Actions

The example uses these User Action slots:

| Slot | Action |
| --- | --- |
| 2 | Previous answer choice on Front; previous result card on Back (Up) |
| 3 | Next answer choice on Front; next result card on Back (Down) |
| 4 | Previous question (Left) |
| 5 | Next question (Right) |
| 6 | Toggle ATG diagnostics |
| 7 | Select / deselect the focused answer choice |
| 8 | Toggle Overview / editing |

Slots 7 and 8 are deliberately separate from Anki's A button, which remains Show Answer. Assign the slots to the corresponding controls in AnkiMobile. On the touchscreen, answer choices and navigation controls are tappable.

Only slots 2/3 are view-aware: they focus answer choices on Front and result cards on Back. The broader idea of a general context-sensitive router for arbitrary User Actions remains future work; the other Activity actions keep their documented behavior, and Overview remains read-only except for returning to editing.

## Scope

Activity v1 supports Categorize in either Source → Target or Target → Source direction. Every question may have multiple correct choices, and choices may be reused across questions. Facts and distractor rows remain ID-based plain text. Dimension rows may add an optional rich HTML fragment; image display is supported when the referenced media already exists in Anki. Dedicated audio playback and media-file packaging are not included.

Sequence exercises, such as arranging SQL clauses into a valid order without asking for numeric positions, are a separate future activity type and are not implemented by this example.

## Generate

From the repository root:

```bash
python3 generator.py generate examples/activity_categorize/template.json --output /tmp/anki-template-activity
```

Install the generated Front, Back, and Styling in a test note type. JavaScript is embedded automatically; do not install `javascript.js` separately. The test note type must include all fields listed in `INSTALL.txt`.
