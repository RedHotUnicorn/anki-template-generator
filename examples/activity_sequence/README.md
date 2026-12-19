# Sequence Activity example

This example asks the learner to reconstruct the canonical order of SQL clauses.

## Anki field

Create one field: `Clauses`.

Enter one row per line. The first column is the numeric canonical position; the second is the label shown on the card.

```text
| 1 ~ FROM
| 2 ~ WHERE
| 3 ~ GROUP BY
| 4 ~ HAVING
| 5 ~ SELECT
| 6 ~ ORDER BY
```

Position values must be finite numbers and unique. Gaps are allowed; rows are sorted numerically on Back. Duplicate visible labels are allowed because each source row has its own identity. The numeric position is never displayed on Front.

## Front interaction

The Front starts with all rows in a shuffled order.

- Tap a row's text to select it. The selected row gets the same persistent focus treatment used by Activity components.
- Drag the small handle (`⠿`) to reorder the selected row. The handle is the drag target; the row text remains available for selection and normal page scrolling.
- Reordering is saved immediately. Anki's normal Show Answer action takes the learner to Back.

The keyboard bindings use Up/Down to change focus and Shift+Up/Down to move the selected row. The configured User Action slots are:

| Slot | Action |
| --- | --- |
| 2 | Focus previous row |
| 3 | Focus next row |
| 4 | Move selected row up |
| 5 | Move selected row down |
| 6 | Toggle ATG diagnostics |
| 7 | Scroll card up |
| 8 | Scroll card down |

Slots 2–5 are semantic actions and can be assigned to taps, swipes, or a controller in AnkiMobile. Slots 7/8 scroll the card freely up/down, including through a long Back result. They do not replace Anki's A / Show Answer action.

## Back evaluation

Back restores the exact order submitted on Front. Each position shows the learner's item beside the correct item; the summary reports how many positions are correct. No Anki grade or scheduler state is changed.

## Manual Anki checks

Generate the example:

```bash
python3 generator.py generate examples/activity_sequence/template.json --output /tmp/anki-template-sequence
```

Create a test note type with the `Clauses` field, install the generated Front, Back, and Styling, then add a note using the rows above.

Check the following in Anki Desktop and AnkiMobile:

1. Front starts shuffled and never displays the numeric positions.
2. Tapping the text selects a row and keeps the selected marker visible.
3. Dragging only the handle moves the row; dragging the text area still allows ordinary page scrolling.
4. A drag updates the displayed order and the selection remains on the moved row.
5. User Actions 2/3 change focus; 4/5 move the focused row without changing its identity.
6. Show Answer restores the exact submitted order and reports each position against the canonical order.
7. On a long Back result, User Action 8 scrolls down and User Action 7 scrolls up without changing the submitted order.
8. Test a fully correct order, a partially correct order, and a completely incorrect order.
9. Check Night Mode, narrow phone width, long labels, and repeated taps/drags near the top and bottom boundaries.

Node tests cover the parser, ordering model, state, controller, and generated template. They do not replace the client checks above: Pointer Events, native User Actions, WebView storage, and actual touch/scroll interaction still require manual verification in Anki.
