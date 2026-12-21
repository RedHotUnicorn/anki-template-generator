# Categorize — information architecture and cross-activity review

**Reviewed:** 2026-12-21  
**Context:** Owner review of the generated Categorize Front after the first Editorial implementation (PR #122).  
**Scope:** Card information architecture and task-specific visual semantics. This is not a proposal for a generic Activity runtime.

## Executive decision

Categorize needs a second presentation pass. The first implementation established the Editorial surface language and a question-by-category matrix, but the owner review exposed information-architecture problems that styling alone cannot solve.

The approved direction is:

1. **Front editing:** one current question with its question navigation next to the question; the full multi-select category pool is the only place where the current answer is shown. Remove the duplicate “Selected answers” section.
2. **Front Overview:** retain a read-only hierarchical list of every question and its selected categories. This is the concise overview of current work, not the result view.
3. **Back:** make the same question → categories hierarchy the primary result presentation. Explain each relation as selected/correct, missed/correct, selected/extra, or not selected. Keep the matrix as a collapsed secondary “Matrix overview”.
4. **Focus and selection:** make these visibly distinct. A checkbox communicates the selected relation; a full-row focus treatment communicates the current navigation target. Suppress the generic outer active-section rail for Categorize only.
5. Keep the current schema, answer model, evaluator, persistence, Python generator, and User Action mappings unchanged.

## 1. Findings from the owner’s generated-card review

### Front — duplicated answer state

The “Selected answers” summary repeats information already present in the complete category pool. It consumes vertical space and makes the learner scan the same state twice. Remove it; the selected state must be visible directly in the category choices.

### Front — question navigation is detached from its subject

The current question name (for example, Berlin) is near the top, while Previous / Next question controls sit below the entire category pool. The count is separately placed in the top-right header. This splits one operation across two distant locations and makes the counter's meaning unclear.

Move Previous / count / Next into a compact question navigator beside the question label. Remove the duplicated top-right question counter and the bottom Previous / Next controls. Keep the Overview action separate from question navigation, in the contextual header.

### Front — multi-select semantics are unclear

The current hollow circle resembles a radio button, although one question may be assigned multiple categories. Render the pool marker as a checkbox: checked for a selected relation, empty for an unselected relation.

Focus remains independent. The focused row needs a perceptible, full-row treatment (soft surface plus a clear outline or perimeter), not only two faint green horizontal rules. If the row is both selected and focused, both meanings must remain apparent.

### Overview — retain hierarchy

The Overview is a read-only overview of the learner’s current assignments. Its natural reading order is parent question followed by its selected category children. Keep this as a hierarchy, not a matrix, content tabs, or a stack of decorative chips. Activating a question row returns to editing that question.

### Back — hierarchy first, matrix second

The matrix is a useful comparison tool, but it is not the first representation most learners need. Back should open with a hierarchical result list: each question followed by its category relations and explicit result labels.

Every category must remain accounted for. To avoid a long repeated neutral list, show selected-correct, missed-correct, and selected-extra relations as individual rows; group neutral, unselected categories into one clearly labelled “Not selected” child row, retaining all names. A category can legitimately have different states under different questions.

Keep the question-by-category matrix as a collapsed secondary disclosure named “Matrix overview”. It must use the exact same relation states as the hierarchy rather than introducing a second evaluation model.

## 2. Cross-activity comparison

Collection, Categorize, and Sequence are related interactive-item components, but their data and operations are not interchangeable. Share semantic clarity and Editorial foundations; do not force a shared layout.

### Collection — typed records, not learner-selected answers

Evidence:
- examples/collections/choices/template.json defines a table with a boolean correct column and a text value column. Front displays only value; Back restores the same sampled rows and reveals the stored boolean.
- examples/collections/sql-order/template.json defines numeric position and text clause columns. Front shuffles rows; Back restores and sorts by numeric position.
- Collection is rendered by components/repeatable.py and the shared repeatable.js runtime. It is not a separate interactive selection controller.

Implications:
- A boolean true/false marker in Collection is a property of the source record. It is not a learner selection, a focused row, or a checkbox.
- Collection should continue to read as aligned structured records/cells with a stable type/value gutter and open row rhythm.
- Do not copy Categorize checkboxes, question navigation, Overview hierarchy, or a many-to-many result matrix into Collection.

### Sequence — ordinal reordering, not category assignment

Evidence:
- examples/activity_sequence/README.md documents a shuffled Front list, selection of one row, a distinct drag handle, and movement through pointer drag or User Actions 4/5.
- sequence_ui.js stores the current selected row identity and order. The selected row is the current move target; the handle is specifically the drag target.
- Back compares each submitted position with its canonical item. Its primary structure is an ordinal position and a submitted-versus-correct pair.

Implications:
- Sequence needs a strong current-row/move-target state and a clear drag handle. It should not use Categorize’s checkbox semantics: a Sequence row is not a reusable category relation.
- Sequence Back should remain position-oriented. A question → category hierarchy or relation matrix would obscure its one-dimensional ordering task.
- Its current left marker on the selected Front row and focused Back result is local to Sequence. Do not remove or globally restyle it as a side effect of fixing Categorize’s outer active-section rail. Review Sequence’s own row treatment in its dedicated phase.

### Categorize — many-to-many relation editing

Evidence:
- activity_ui.js exposes separate question navigation, group focus movement, answer toggling, and Overview view switching.
- One question can have multiple selected categories, and one category can recur under multiple questions.
- The evaluator already supplies selectedGroupIds, correctGroupIds, matchedGroupIds, missingGroupIds, and incorrectGroupIds.

Implications:
- The category pool is a set of multi-select targets, not a Collection of typed data and not a Sequence.
- Question navigation, category focus, and selected relation are three distinct states/actions.
- A hierarchy is the primary mental model on Overview and Back. The matrix is a secondary cross-question comparison.

## 3. Shared Editorial principles versus task-specific behavior

| Shared principle | Collection | Categorize | Sequence |
|---|---|---|---|
| Calm canvas, restrained palette, legible typography | Yes | Yes | Yes |
| Open rows and meaningful separators before decorative cards | Yes | Yes | Target direction; preserve handle affordance |
| Touch-sized controls and keyboard/User Action access | List controls | Category, question, Overview controls | Row focus, movement, drag handle |
| State is not communicated by colour alone | Typed marker and value | Checkbox + focus perimeter + text state | Selected row + handle + positional correctness |
| Current focus is visibly distinguishable | Only where an actual list control needs it | Focused category/question/result row | Selected move target/result position |
| Same generic visual layout | No | No | No |

Do not create a common “Activity screen” shell or universal interaction router in this pass. Reuse semantic tokens and accessible state patterns, but preserve task-specific DOM and composition.

A Multiple Choice exercise is a conceptual neighbour for single/multi-select feedback, but there is no separate Multiple Choice runtime in the current repository. It must not be used to justify new schema or runtime abstractions here.

## 4. Implementation boundary

### Front
- Remove the duplicate selected-answer summary.
- Put question Previous / position / Next beside the current question label.
- Put the Overview action in the contextual header.
- Preserve the flat category pool, existing category ordering, rich content, selection toggling, category focus, question navigation, and controller state.
- Change the category marker to a checkbox treatment and make focus a clear full-row state.
- Disable the generic outer active-section rail for Categorize only.

### Overview
- Keep the existing read-only view and select-question return action.
- Present each question as a parent row and its selected categories as indented child values, not pills.
- Keep the active question visually distinct without a left rail.

### Back
- Render a question → category hierarchy as the default visible result.
- Show selected-correct, missed-correct, and selected-extra categories as individual labelled children.
- Group all neutral unselected categories into a labelled child line without dropping names.
- Put the existing matrix inside a native collapsed disclosure. Matrix cells and hierarchy must derive from the same existing evaluator result arrays.
- Keep result focus navigation on question rows and preserve AnkiMobile's bottom-bar scroll clearance.

### Explicit non-changes
- No Python generator or component registry changes.
- No schema, Collection parser, Selection Engine, evaluator, attempt-state schema, persistence, or User Action mapping changes.
- No change to Sequence behavior or CSS.
- No change to Anki's Show Answer/review lifecycle.

## 5. Verification

Automated tests should cover:
- Front DOM has one answer surface (the category pool), no duplicate selected summary, and question navigation is next to the current question.
- Existing User Actions 2/3 still move category focus; 4/5 still move questions; 7 toggles the focused relation; 8 toggles Overview.
- Checkbox state and focus state remain independent.
- Overview keeps every question and selected category in parent/child order.
- Back hierarchy contains every category exactly once per question, grouping neutral categories without losing rich category labels.
- Matrix disclosure is collapsed by default and maps exactly the same four relation states.
- Result row focus, ARIA state, and AnkiMobile bottom-bar clearance still work.
- Night Mode and mobile CSS retain visible state distinction.

Manual Anki acceptance remains necessary for actual Desktop/AnkiMobile WebView rendering, touch interaction, rich labels, long names, and the details disclosure.
