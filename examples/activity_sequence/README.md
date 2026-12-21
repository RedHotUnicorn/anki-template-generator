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
| 2 | Focus previous row / result |
| 3 | Focus next row / result |
| 4 | Move selected row up (Front) |
| 5 | Move selected row down (Front) |
| 6 | Toggle ATG diagnostics |

Slots 2/3 are view-aware: on Front they move focus between rows; on Back they move focus between result rows and automatically scroll the focused result into view. Slots 4/5 reorder the selected row on Front only. These actions can be assigned to taps, swipes, or a controller in AnkiMobile. They do not replace Anki's A / Show Answer action.

## Back evaluation

Back restores the exact order submitted on Front. Each position shows the learner's item beside the correct item; the summary reports how many positions are correct. No Anki grade or scheduler state is changed.

## Editorial visual language

Sequence uses the same Editorial visual foundation as Vocabulary Starter and Categorize, while keeping its own ordering semantics.

- Front is an open vertical list with horizontal separators, not a stack of rounded cards.
- The selected row is the current move target and is highlighted between horizontal rules. It is not a checkbox state.
- The grip remains the dedicated drag target with its own 44px touch width. The value/text area remains independently tappable and scrollable.
- Back uses open position rows: position number, submitted item, correct item, and a correctness symbol. Values use the serif content style; the comparison labels remain secondary metadata.
- On narrow screens the two comparison values stack rather than becoming cramped columns.
- Selected/focused rows use a soft paper tint and horizontal rules. There are no coloured left-side rails.

The design intentionally shares typography, spacing, paper canvas, and state clarity with the other Editorial components. It does not reuse Categorize's multi-select controls or hierarchy.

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
7. On a long Back result, User Actions 2/3 move focus through result rows and keep the focused row visible above AnkiMobile's answer bar.
8. Test a fully correct order, a partially correct order, and a completely incorrect order.
9. Check Night Mode, narrow phone width, long labels, and repeated taps/drags near the top and bottom boundaries.

Node tests cover the parser, ordering model, state, controller, and generated template. They do not replace the client checks above: Pointer Events, native User Actions, WebView storage, and actual touch/scroll interaction still require manual verification in Anki.
