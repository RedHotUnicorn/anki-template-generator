# Activity architecture audit (historical pre-Sequence snapshot)

> **Historical snapshot:** this read-only audit records the architecture before Sequence was implemented. The proposed Sequence vertical slice has since shipped as a separate `sequence` / `sequence_reveal` pair. Its current architecture and remaining follow-ups are documented in [ARCHITECTURE.md](../ARCHITECTURE.md), [STATUS.md](../STATUS.md), and the [Post-Activity Architecture Audit](POST_ACTIVITY_ARCHITECTURE_AUDIT.md). Recommendations below describe the reasoning at that earlier point; they are not current implementation instructions unless repeated in the post-implementation audit.

## Findings

### 1. Collection already provides the right authoring pattern, not the interaction

The `collection` component reads a typed delimited table, selects rows, and renders cell values. Its numeric column ordering is sufficient to reveal a canonical order on Back, as demonstrated by SQL Clause Order. It has no user-response model, no reorder controller, and no correctness evaluator.

**Recommendation:** leave Collection read-only. Sequence may consume the same kind of typed table, but it should be a separate Activity component with a separate answer lifecycle.

### 2. The current Activity state contract is Categorize-specific

The parser and Direction Model in `activity.js` turn two-sided facts into items, groups, and many-to-many correct relations. `activity_state.js` validates `items`, `groups`, and `answers[itemId] = groupId[]`; its mutation API toggles those assignments and its evaluator reports missing and extra group links. `activity_ui.js` is similarly built around a current question, focused group, answer toggles, Overview, and per-question results.

A Sequence answer is an ordered array of item IDs. It has no groups or directional relation map. Forcing it into `correctGroupIds` / `answers` would distort both the state contract and the evaluator.

**Recommendation:** add a Sequence-specific parser/model, answer state operations, evaluator, and UI. Reuse persistence/lifecycle primitives only where their contracts are genuinely common. Do not change Categorize's schemaVersion-1 state shape merely to make Sequence fit.

### 3. Pairing and validation are currently hard-coded for Categorize

The registry has `categorize` and `categorize_reveal`; Component Mode validation separately collects those types, requires exactly one Front component and one matching Back reveal, and injects the Front config into the reveal. This is not yet a generic Activity-pair registry.

**Recommendation:** add an explicit `sequence` / `sequence_reveal` pair and validate its field/column references, numeric unique positions, and matching stable ID. A generic pair abstraction is worth considering only if a third Activity type demonstrates the need; do not build a plugin framework now.

### 4. Runtime bundling and User Actions need a narrow extension

`runtime/bundle.py` currently bundles `activity.js`, `activity_state.js`, and `activity_ui.js` as one Categorize runtime group. Component Mode includes that group when it sees the Categorize pair. The Interaction Layer exposes Categorize-specific global action names, while validation only accepts those Activity actions when a Categorize component exists. `CardConfig.components` likewise recognizes Collection and Categorize hosts.

**Recommendation:** make Sequence runtime inclusion conditional on its pair and register Sequence semantic actions through the existing Interaction Layer. Keep action meaning semantic (focus item, move item, focus result); map those actions to keyboard keys or User Action slots in template configuration. Extend CardConfig for Sequence only when a concrete per-note override is defined.

### 5. There are two table tokenizers

Collection parsing lives in `repeatable.js`; Activity's `activity.js` has its own tokenizer with support for bounded column splitting. Their current consumers have different needs and error contracts.

**Recommendation:** do not extract a generalized table parser as a prerequisite. When Sequence implementation starts, compare the exact delimiter, escaping, blank-row, and validation rules. Extract a small shared tokenizer only if the new consumer can use the same tested contract without weakening either existing parser.

## What is reusable

- Anki field carriers and the existing delimited-table authoring convention.
- Stable component IDs and Front/Back pairing as a configuration pattern.
- Attempt identity, context signatures, guarded storage, and the rule that Back must restore the exact Front attempt.
- The existing Interaction Layer for keyboard and Anki User Action bindings.
- Existing CSS conventions, diagnostics reporting, test harnesses, and conditional runtime bundling.

These are patterns or infrastructure to reuse; they do not imply that the current Categorize data model or UI is generic.

## Original recommended implementation boundary (historical)

The original recommendation was to build Sequence as a vertical slice with its own data model and response payload. That work has since been completed. The current implementation keeps the shared attempt envelope/persistence and low-level table tokenizer narrow while retaining Activity-specific answer payloads and evaluation.

The original first-slice checklist was:

1. Validate the `sequence` / `sequence_reveal` pair and its typed table columns.
2. Parse rows and build a canonical order by numeric position; create a shuffled Front order.
3. Implement ordered-ID answer updates and persistence.
4. Restore the exact attempt and evaluate position-by-position on Back.
5. Add row selection, a dedicated drag handle, and semantic focus/move controller actions.
6. Add Node coverage and perform manual Desktop/AnkiMobile QA.

At the time of this audit, no broad Activity refactor was justified before the proposed Sequence slice. The subsequent implementation supplied the concrete comparison points; see the post-implementation audit for the resulting shared seams.

## Decision summary

- Keep Collection as a display/sorting component.
- Keep Categorize's relational model intact.
- Treat Sequence as a distinct Activity with an ordered-list answer.
- Reuse the attempt lifecycle concepts, not Categorize's answer shape.
- Defer generic Activity abstractions and parser extraction until a second concrete consumer proves they are needed.
