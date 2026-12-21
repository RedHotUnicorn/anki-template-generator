# Categorize — Editorial implementation (approved concept v4)

The implementation follows the approved **Editorial Concept v4** reviewed on 2026-12-21. The visual reference is the v4 wide/mobile SVG package delivered in the conversation. The earlier SVGs in this directory described the superseded v2 exploration and are removed from this change so they cannot be mistaken for the approved design.

## Shared Editorial language

Categorize is not a miniature app screen. It is an Anki activity expressed through the same visual language as Concept A — Lexicographic Entry:

- Warm paper canvas and a shared restrained semantic palette.
- Serif typography for the question and meaningful section headings.
- Compact secondary metadata.
- Open reading sections with quiet horizontal dividers.
- Soft tint and horizontal rules for focus/selection; no green vertical left rail.
- No nested white cards or decorative pill collections.
- Touch-sized controls and natural document scrolling.

The composition is task-specific. It does not copy the Lexicographic Entry heading grid.

## The three existing views

### Front — edit one question

The current question is the visual anchor. The selected-answer summary and the complete flat category pool remain visible.

- The selection marker stays before the category name, matching the existing DOM order in `activity_ui.js`.
- A check mark means selected; a hollow marker means not selected.
- Category focus is independent from selection. Focus uses a light tint and horizontal top/bottom rules.
- Question navigation, category focus, answer toggle, and Overview keep their existing controls and User Action mappings.

### Front — Overview

Overview remains read-only and shows all questions with their current assignments.

- Rows are open index rows, not separate cards.
- The current question uses a light tint and horizontal rules, never a left rail.
- Tapping a row still returns to editing that question.
- Existing answers and controller position are preserved.

### Back — results

The Back now renders one semantic relation matrix:

- Rows are questions.
- Columns are the complete category pool, shown once in the normal matrix layout.
- Each cell represents the relation between that question and category.
- The legend states the meaning explicitly: selected/correct, missed/correct, selected/extra, or not selected.
- The row heading retains the overall question status.
- Result focus remains row-based and works with the existing previous/next result actions.

The matrix uses the evaluator's existing `matchedGroupIds`, `missingGroupIds`, and `incorrectGroupIds`. No answer is re-evaluated in the renderer.

### Responsive and high-cardinality behavior

- With up to 8 categories, wide screens use a real HTML table with readable fixed columns.
- On narrow screens, the same table reflows into per-question groups with two columns of category/state pairs. No horizontal scrolling is introduced.
- With more than 8 categories, all screen sizes use the grouped relation-list presentation instead of squeezing a wide matrix. Wide layouts use two category columns per question; narrow layouts keep the same compact two-column arrangement.
- Every category remains represented, including neutral distractors. The high-cardinality fallback changes layout only; it does not omit relations.

## Implementation boundary

| Area | Change |
|---|---|
| Front visual treatment | Editorial CSS only |
| Overview visual treatment | Editorial CSS only |
| Back result structure | Presentation-only change in `activity_ui.js` |
| Responsive layout | CSS only |
| Python generator | Unchanged |
| Component schema/configuration | Unchanged |
| Selection engine and evaluator | Unchanged |
| Attempt persistence | Unchanged |
| User Actions/controller semantics | Unchanged |
| Anki review lifecycle | Unchanged |

The Back renderer only rearranges values already supplied by the saved attempt and evaluator. It does not modify scoring or persistence.

## Automated coverage

Node-backed tests cover:

- The 5-category example matrix and all four relation states.
- The 20-category fallback, ensuring every category remains in every question row.
- Accessible cell labels and result-row focus.
- The removal of the old green left focus rail.
- Existing controller navigation and AnkiMobile bottom-bar scroll clearance.

## Manual Anki acceptance still required

Automated tests verify the renderer's DOM and relation semantics, not the embedded WebView's final visual layout. Before merging, inspect the generated card in Anki Desktop and AnkiMobile:

1. Five-category matrix on a wide screen.
2. Five-category reflow on a narrow phone.
3. Twenty-category fallback with long category names.
4. Long/rich category labels and rich question content.
5. Result navigation to the last question and the AnkiMobile bottom-bar clearance.
6. Front focus versus selected state; Overview current row.
7. Night Mode and text contrast.

Do not run Anki or modify a personal collection as part of automated validation.
