# Sequence Activity — original proposal (historical)

> **Historical design snapshot:** this proposal records the initial Sequence contract and implementation boundary. The `sequence` / `sequence_reveal` pair is now implemented in Component Mode `schema_version: 3`. The basic scenario has been manually verified by the project owner in Anki Desktop and AnkiMobile; the remaining client checks are tracked in [STATUS.md](../STATUS.md) and [TESTING.md](../TESTING.md). Use [ARCHITECTURE.md](../ARCHITECTURE.md) for the current technical design. The acceptance checklist at the end remains useful as a reference, but it is no longer a plan to implement Sequence from scratch.

## Goal and boundary

Sequence is a separate interactive Activity for exercises where the learner must reconstruct one correct order from a shuffled set of items. The SQL clause-order exercise is the first example: the learner sees clause names without their numeric positions, arranges them, and checks the result on Back.

This is not a mode of `Collection`. Collection displays, selects, and sorts source rows; it does not collect or evaluate an order submitted by the learner. It is also not a Categorize setting: Categorize records relations from one item to one or more groups, while Sequence records one ordered list of item IDs.

The first version should stay deliberately narrow: one ordered list, one correct order, no groups, no pair matching, no Anki scheduling or grading integration.

## Proposed data contract

Use the existing hand-editable delimited-table field format. For SQL:

```text
| 1 ~ FROM
| 2 ~ WHERE
| 3 ~ GROUP BY
| 4 ~ HAVING
| 5 ~ SELECT
| 6 ~ ORDER BY
```

The table has a numeric order column and a text value column:

```json
{
  "field_content": {
    "Clauses": {
      "format": "delimited",
      "shape": "table",
      "row_separator": "\n|",
      "column_separator": "~",
      "columns": [
        {"name": "position", "type": "number"},
        {"name": "clause", "type": "text"}
      ]
    }
  }
}
```

Proposed Front/Back pairing:

```json
{
  "front": [
    {
      "type": "sequence",
      "id": "sql-clause-order",
      "field": "Clauses",
      "position_column": "position",
      "value_column": "clause"
    }
  ],
  "back": [
    {
      "type": "sequence_reveal",
      "for": "sql-clause-order"
    }
  ]
}
```

Contract for the first version:

- `position_column` must reference a numeric column; `value_column` must reference a text column.
- Position values must be unique. Gaps are allowed; Back sorts by numeric position ascending.
- Every source row is one distinct item. Duplicate display text is allowed because identity is the row's source index within the signed source data, not its visible label.
- The numeric position is never displayed on Front. Front shuffles the item presentation order; it does not alter the canonical order in the source.
- The first version includes all valid rows. Subset selection, multiple sequences, ties, and rich HTML inside sequence items are deferred.
- If source data changes between Front and Back, the stored attempt must fail context validation rather than silently evaluate against different rows.

This format reuses the existing Anki-friendly table authoring pattern and the SQL data already demonstrated by Collection. It does not require the user to enter JSON in a note field.

## Interaction and answer contract

On Front, show all sequence items in a shuffled vertical list. Tapping the row's text selects it and shows the persistent active-row marker. A dedicated handle lets the learner drag that row to any insertion position. Keep the drag gesture on the handle only (with touch handling disabled there during the gesture) so tapping the text selects the row and dragging/scrolling elsewhere on the card remains ordinary page interaction.

For a controller, keep focus distinct from movement: `sequence.item_focus_previous` / `sequence.item_focus_next` move focus between rows, and `sequence.item_move_up` / `sequence.item_move_down` move the focused row one position. The concrete User Action slot numbers remain a template-level mapping, not a hard-coded Sequence requirement. Keyboard bindings invoke the same semantic actions.

Persist the current ordered list of item IDs after every successful move. Anki's normal Show Answer action remains the hand-off from Front to Back; Sequence does not add its own submit button.

On Back, restore the exact attempt and show:
- the learner's submitted order;
- the canonical order sorted by `position`;
- position-level correctness and an overall all-correct result.

The answer payload is an ordered array of item IDs, not a map of item IDs to group IDs. Evaluation compares the submitted ID at each index with the canonical ID at that index. The UI may show incorrect positions, but it does not assign an Anki grade or alter scheduling.

## State and lifecycle

A Front attempt captures the selected source rows, their content, the canonical order, and the shuffled starting order. Each reorder updates the submitted order and is persisted through guarded storage. Back restores that same snapshot and evaluates it.

Reuse the existing Activity concepts of a Front/Back pair, stable component ID, attempt identity, context signature, and guarded persistence where their contracts fit. Keep the Sequence-specific answer data and evaluator separate from Categorize's many-to-many answer map.

## Explicitly out of scope for v1

- Partial/random subsets, multiple sequences, parallel tracks, and nested ordering.
- Rich HTML or audio playback inside sequence items.
- Pair matching, categorization, automatic note creation, or Anki scheduler/grade integration.
- A generic visual exercise builder inside Anki.

## Original acceptance checklist (historical reference)

Automated tests should cover numeric sorting (including values such as 2 and 10), rejection of duplicate positions, shuffled initial order, move-up/move-down boundaries, persistence after every move, Front-to-Back restoration, data-change invalidation, exact and partially correct orders, duplicate visible labels, and generated pair/field validation.

Manual Anki Desktop and AnkiMobile checks must verify row selection, drag-handle movement, ordinary text-area/page scrolling, controller focus and movement, Show Answer restoration, Night Mode, narrow screens, and WebView storage behavior. Node tests alone cannot establish those client behaviors.
