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

The Front shows one current question and the complete flat category pool.

- The question navigator (Previous, position, Next) sits beside the question label. It reports the current question and total count; it does not duplicate navigation at the bottom of the card.
- The Overview action stays in the contextual header.
- The category pool is the only selected-answer display. There is no separate “Selected answers” summary.
- Tap a checkbox row to add or remove that question-to-category relation. A question may have multiple categories; a category may be reused by several questions.
- The checked state represents the selected relation. The outlined/tinted row represents the current keyboard/controller focus. These states are independent.
- User Actions 2/3 move category focus; slot 7 toggles the focused relation; slots 4/5 move between questions.

## Front Overview

Overview is a separate, read-only view of all current assignments.

- Each question is shown as a parent item.
- Its selected categories are indented child values, not separate cards or a matrix.
- The currently active question has a quiet full-row highlight.
- Tap a question row to return to editing it, or use “Back to editing” to return to the previously active question.
- Switching views does not discard answers or the controller position.

## Back results

Back restores the same attempt and opens with the hierarchical question → categories result view.

- Each question is a parent row and its category relations are shown beneath it.
- `✓ Selected · correct`, `＋ Missed · correct`, and `× Selected · extra` are shown as individual category rows.
- Neutral unselected categories are grouped into one `Not selected` row for that question; every category name remains visible.
- The same category may have a different result under different questions. For example, Bavaria is an extra selection for Berlin but a correct relation for Munich.
- The result summary reports correct, partial, incorrect, and unanswered questions.
- “Matrix overview” is a collapsed secondary view for comparing all questions against the common category set. It uses the same result states as the hierarchy.

The hierarchy and matrix are two presentations of the existing attempt/evaluator data. They do not use separate scoring logic.

## 8BitDo Micro / Anki User Actions

The example uses these User Action slots:

| Slot | Action |
| --- | --- |
| 2 | Previous answer choice on Front; previous result question on Back (Up) |
| 3 | Next answer choice on Front; next result question on Back (Down) |
| 4 | Previous question (Left) |
| 5 | Next question (Right) |
| 6 | Toggle ATG diagnostics |
| 7 | Select / deselect the focused category |
| 8 | Toggle Overview / editing |

Slots 7 and 8 are deliberately separate from Anki's A button, which remains Show Answer. Assign the slots to the corresponding controls in AnkiMobile. On the touchscreen, category choices and question-navigation controls are tappable.

Only slots 2/3 are view-aware: they focus category choices on Front and result questions on Back. Slots 4/5 continue to navigate questions on Front only. Overview remains read-only except for returning to editing.

## Selection override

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

## Manual Anki checks

Generate the example:

```bash
python3 generator.py generate examples/activity_categorize/template.json --output /tmp/anki-template-activity
```

Create a test note type with the fields listed above, install the generated Front, Back, and Styling, then add a note using the rows above. JavaScript is embedded automatically; do not install `javascript.js` separately.

Check the following in Anki Desktop and AnkiMobile:

1. Front has no duplicate Selected answers summary.
2. The question navigator is beside the current question, shows current / total, and the previous/next arrows work at the boundaries.
3. Overview is in the contextual header; tapping a question row returns to that question.
4. The category marker reads as a checkbox, not a radio button.
5. The selected checkbox and the current focus highlight remain visibly distinct, including when both apply to the same category.
6. Front category navigation (User Actions 2/3) and question navigation (4/5) remain independent; slot 7 toggles the focused category.
7. Overview shows questions with their selected categories as nested child values.
8. Back opens with the hierarchical results; all four relation states are clear and every category is accounted for.
9. “Matrix overview” is collapsed initially and opens the same result data as the hierarchy.
10. Test five categories and a larger set (for example 20), long category names, and rich HTML category content.
11. User Actions 2/3 move Back focus through question results and keep the focused question visible above AnkiMobile's native Bottom Bar.
12. Check Night Mode, narrow phone width, contrast, long question names, and touch targets.

Node tests cover parsing, multi-select state, controller behavior, hierarchy/matrix result mapping, focus, and bottom-bar scroll clearance. They do not replace the client checks above: WebView storage, native User Actions, rich HTML, touch, scroll, and the native details disclosure still require manual verification in Anki.

## Scope

Activity supports either Source → Target or Target → Source direction. Every question may have multiple correct choices, and choices may be reused across questions. Facts and distractor rows remain ID-based plain text; dimension rows may add optional rich HTML. Image display is supported when the referenced media already exists in Anki. Dedicated audio playback and media-file packaging are not included.

Sequence is a separate ordinal reorder activity, not a category selector. Collection is a typed-record list, not a learner multi-select interface. Their design semantics are intentionally kept separate.
