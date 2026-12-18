# Post-Activity Architecture Audit

**Initial audit date:** 2026-12-18  
**Closure date:** 2026-12-19  
**Reviewed baseline:** `dev` at `0aa6d3917ccdbedbad4f1c6b968d188e1869ee00` (Sequence Activity, PR #47)  
**Purpose:** Record the architecture and product-quality findings after the first two Activity types.

## Executive summary

The current architecture does not need a rewrite. Categorize and Sequence should remain separate Activity implementations:

- Categorize answers are many-to-many relations between item IDs and group IDs.
- Sequence answers are ordered arrays of item IDs.

A shared Activity Engine would blur those different answer models and add abstraction without a demonstrated benefit. The useful shared layer is smaller: stable attempt identity/persistence utilities, a public global-action API, a common visual contract, and carefully selected parsing helpers.

These foundations have since been stabilized. The next development phase is a focused Visual Polish pass over the shared Editorial system and remaining component-specific inconsistencies. No generic Activity Engine or architecture rewrite is planned.

## Confirmed implementation and QA

- Component Mode and Custom HTML Mode remain separate generation paths.
- The Component Registry is static metadata plus renderer dispatch; it is not a dynamic plugin system.
- Categorize and Sequence have separate parser, state, evaluator, UI, and conditional asset modules.
- CI on the reviewed baseline passed the Python 3.11 and 3.12 jobs. The repository reported 153 automated tests: 75 general generator tests, 47 Categorize tests, and 31 Sequence tests.
- Sequence's basic user-tested scenario was manually verified by the project owner in both Anki Desktop and AnkiMobile. Client versions and a complete client test matrix are not recorded; this is not a claim that every drag, accessibility, Night Mode, and persistence edge case has passed.
- The post-Sequence wheel/package smoke check was completed in PR #56. CI built and installed a fresh wheel, generated the Vocabulary Starter, Categorize, and Sequence examples outside the checkout, and verified the packaged runtime assets.

## P1 — Stabilization work, in recommended order

### P1.1 Public global-action registration API

**Finding:** `interactions.js` owns the global action registry, but Categorize and Sequence each contain a local registration wrapper that falls back to mutating `AnkiTemplate._globalActions`. That makes an internal property part of the Activity-to-Interaction contract.

**Target:** Expose `AnkiTemplate.registerGlobalAction(name, handler)`; route built-in global actions and Activity actions through it; reject invalid registrations and avoid silently replacing an existing action. Keep dispatch and registry storage internal.

**Acceptance:** Tests load the real Interaction Runtime, verify registration and dispatch through public APIs, verify collisions do not replace the original handler, and confirm neither Activity UI accesses `_globalActions`.

**Status:** Implemented in PR #50; Python 3.11 and 3.12 CI checks pass.

### P1.2 Stronger context signatures

**Finding:** Categorize and Sequence duplicate a stable JSON serializer and a 32-bit FNV-1a context signature in their state modules. The signature participates in restored-attempt identity. A 32-bit digest is unnecessarily collision-prone for this purpose, and the duplicate implementations can drift.

**Target:** Use a stronger deterministic digest while keeping Front/Back calculation synchronous and consistent across supported Anki WebViews. Do not rely on asynchronous Web Crypto APIs. Preserve the canonical serialization contract and explicitly decide whether the persisted state schema or storage-key prefix must change.

**Acceptance:** Identical context produces an identical signature in both Activity paths; changes to relevant context change it; known cross-Activity fixtures are covered; Front/Back restoration remains stable. Migration behavior for already-saved attempts is documented.

**Decision:** Use the same synchronous `fnv1a64-u16:` 64-bit FNV-1a-style digest in both paths. Keep the existing `schemaVersion: 1` state shape and `atg:activity:v1:` / `atg:sequence:v1:` storage-key prefixes. Old eight-hex-digit attempts are intentionally not migrated; Back rejects them as a context mismatch, and the next Front overwrites the stale entry with a fresh attempt.

**Status:** Implemented in PR #51; Python 3.11 and 3.12 CI checks pass.

### P1.3 One visual system for every Component Mode component

**Finding:** The style mismatch is broader than Categorize and Sequence. Editorial currently has 11 CSS files and roughly 31k characters of CSS. A static scan found 103 distinct hex color literals, 17 distinct font-size values, 11 border-radius values, and 45 distinct margin/padding/gap values. There are no CSS custom-property declarations or `var()` references. Several component styles independently define surfaces, controls, selected/focus states, and Night Mode colors.

**Target:** Establish one scoped design contract for all built-in components, not just Activities:
- typography scale and text hierarchy;
- semantic colors for text, muted text, accent, borders, surfaces, success, warning, and error;
- spacing and radius scales;
- shared surface, button, input, and focus/selected/disabled state rules;
- responsive sizing and touch-target minimums;
- consistent Night Mode token overrides.

Keep component-specific structure and behavior. Components should look related, not identical. Retain the current Editorial visual direction unless a later design review chooses otherwise. Define tokens inside the existing card-scope placeholder so styles cannot leak outside the generated card. Migrate incrementally; do not replace all CSS in one risky rewrite.

**Acceptance:** Every built-in Component Mode component uses the same semantic tokens for shared visual concepts. Activity-specific CSS describes layout and unique states rather than redefining the theme palette. Front, Back, mobile widths, and Night Mode receive a consistent review.

**Pilot:** PR #52 introduces scoped semantic tokens and migrates core content/header styles, repeatable lists and Collection, Hint, Regex Input, Categorize, Sequence, and Rich Content. It centralizes Night Mode palette overrides and increases Sequence's primary text to the shared larger body size. The existing Editorial palette and component-specific layouts are retained. The remaining owner visual checkpoint is part of the next Visual Polish phase; it is not an outstanding technical-stabilization blocker.

**Status:** Token pilot implemented in PR #52; Python 3.11 and 3.12 CI checks pass. Broader owner visual review remains deferred to Visual Polish; the pilot is not claimed as a final visual acceptance.

### P1.4 Consolidate only the common attempt/persistence envelope

**Finding:** `activity_state.js` and `sequence_state.js` independently implement stable serialization, context hashing, storage resolution, save/load/remove guards, attempt identifiers, and Front/Back begin/restore lifecycle. Their answer validation and evaluation models are correctly different.

**Target:** After P1.2 settles the identity format, extract only genuinely shared envelope and storage mechanics. Keep Categorize relation validation/evaluation and Sequence order validation/evaluation in their own modules. Avoid a generic Activity base class or plugin/engine abstraction.

**Acceptance:** Shared behavior has one implementation and focused tests; the two Activity state APIs retain domain-specific state shape and validation.

**Implementation:** `attempt_persistence.js` now owns stable serialization/signatures, context-signature handling, prefixed storage-key construction, attempt-ID generation, and guarded JSON save/load/remove operations. `activity_state.js` and `sequence_state.js` delegate to it while retaining their own validators, answer models, evaluation, and lifecycle orchestration. The helper is bundled once whenever either Activity type is present.

**Status:** Implemented in the shared-attempt-persistence refactor; existing Activity and Sequence state tests exercise the adapters, and bundle tests cover conditional inclusion and one-time loading.

### P1.5 Compare and share table tokenization carefully

**Finding:** `activity.js` and `sequence.js` contain near-identical `splitTable` implementations. `repeatable.js` has another structured-table parser with a different DOM/data contract.

**Target:** Compare escaping, whitespace normalization, blank-row handling, row separators, column limits, and error behavior. Extract a small tokenizer only if these contracts genuinely match. Keep each Activity's schema validation and diagnostics separate; do not force Collection to share behavior just to reduce line count.

**Acceptance:** Shared tokenizer tests capture delimiter escaping, custom separators, blank rows, and max-column splits; Activity-specific parser tests preserve their current results.

**Implementation:** Added `table_tokenizer.js` as the shared low-level scanner used by `activity.js` and `sequence.js`. It preserves escaped row/column separators and backslashes, normalizes CRLF/CR line endings and blank lines, skips empty rows, and supports each caller's maximum column split. Activity- and Sequence-specific parsing, validation, diagnostics, and output models remain separate. Collection's `repeatable.js` parser is unchanged because it has a different HTML/DOM contract. The helper is conditionally bundled once whenever either Activity pair is present.

**Status:** Implemented in the shared table-tokenizer refactor; focused Node-backed tokenizer tests and existing Activity/Sequence parser tests cover the behavior, while component tests check conditional inclusion and load order.

### P1.6 Runtime and release verification

**Findings:**
- `rendering/scripts.py::_inline_javascript()` has an early-return condition that accounted for `include_sequence_runtime` but omitted `include_activity_runtime`. The current Component Mode orchestrator also enables the Interaction Runtime for Activities, so normal generated Activity templates were not known to fail; the helper's direct contract was incomplete.
- CI unit tests and current baseline snapshots do not replace a fresh post-Sequence wheel installation check.
- The four output baselines cover existing Component Mode and Custom HTML scenarios, but do not snapshot complete Categorize or Sequence generated bundles.

**Implementation:** Added `include_activity_runtime` to the inline-runtime early-return guard and a direct unit regression that exercises Activity-only and Sequence-only inclusion with all other runtime flags disabled. Added a dedicated GitHub Actions wheel-smoke job: it builds a wheel, installs it into a clean virtual environment, changes to a directory outside the checkout, and uses the installed CLI to generate the Vocabulary Starter, Categorize, and Sequence examples. The smoke check verifies that the package is loaded from the virtual environment, the required runtime assets are present in the wheel, and Activity/Sequence bundles contain their respective UI runtime plus the shared table tokenizer. The generated-output baselines remain unchanged because normal orchestrated output was already activating the runtime through other flags. Full Activity/Sequence bundle snapshots were not added; the focused parser/runtime tests, generated-bundle assertions, and fresh wheel smoke provide more direct coverage without duplicating large output snapshots.

**Status:** Merged in PR #56. CI passed the generated-output baseline, all 164 tests on Python 3.11 and 3.12, and the independent wheel build/install/generation smoke job.

## P2 — Follow-up quality and product backlog

### Runtime and maintainability

**P2.1 implementation:** A focused Node-backed DOM/pointer harness verifies the dragged-row state, cancellation via both supported events, and successful reorder cleanup. These tests exercise the runtime's DOM contract but do not replace manual Anki/WebView checks.

- `activity_ui.js` and `sequence_ui.js` duplicate small DOM helpers such as element/button creation, clearing, and error rendering. Extract only after a third concrete caller or a clear maintenance benefit appears.
- **Resolved in P2.1:** removed the duplicate `readConfig()` definition from `sequence_ui.js`.
- **Resolved in P2.1:** the dragged Sequence row now receives `.is-dragging` after the movement threshold is crossed, and drag indicators are cleared on completion.
- **Resolved in P2.1:** `pointercancel` and `lostpointercapture` clear both `.is-dragging` and `.is-drop-target` without committing the reorder; successful pointer-up also clears transient indicators.
- **P2.4 implemented and manually verified:** while a Sequence handle is dragged near the top or bottom edge, the runtime auto-scrolls the nearest scrollable ancestor or the page and recalculates the drop target as rows move. The owner reports that long-list auto-scroll works; the exact client and version were not recorded.
- **Resolved in PR #59:** Categorize resolves the current Front controller through its card-local host instead of keeping a module-level array of host/controller pairs. This aligns lookup with Sequence and avoids retaining a global list of detached hosts; it is a lifecycle simplification, not a claim that a memory leak was reproduced.
- Large modules (`repeatable.js`, `interactions.js`, and `config/component.py`) have multiple responsibilities. Split at demonstrated seams, not by line count alone.

### Automated and client testing

- Sequence now has a Node-backed fake-DOM/Pointer Events harness for drag start, successful reorder, cancellation, and top/bottom edge auto-scroll. It does not emulate the actual Anki WebView.
- **Resolved in PR #64:** split the broad `test_activity_ui.py` controller test into focused checks for state/persistence/Overview, Front focus actions and touch selection, global action registration, Back result navigation/focus, and mobile Bottom Bar scroll clearance. The Node scenario is initialized once per test class.
- **Resolved in PR #65:** exercise the real Interaction Runtime User Action bridge using the Categorize example's configured slots. Tests call `window.userJs2`–`window.userJs8` and verify Front group/question focus, answer toggle, Overview blocking, and action-slot readiness.
- **Manually verified by the owner on AnkiMobile:** Categorize Back result navigation reaches the final result above the native Bottom Bar; Front User Actions 2/3 move answer focus, 4/5 move between questions, 7 toggles the focused choice, and 8 opens/closes Overview. These specific mobile paths are confirmed. The owner has also done an exploratory manual spot-check by clicking through Categorize Front and Back on Anki Desktop; individual behaviors were not checked systematically. The owner has additionally checked Categorize Front and Back in Night Mode on Linux and reports that both work. The owner has additionally checked Categorize on a narrow iPhone screen: long category labels, Overview, and Back result scrolling all work. Other remaining client-specific scenarios remain open.
- **Manually confirmed by the owner:** Sequence User Actions 2–5 work, long-list edge auto-scroll works, exact Front-to-Back restoration preserves the submitted order and evaluates positions against canonical numeric order, and drag cancellation clears transient indicators without committing an unfinished reorder. The client/version for these checks was not recorded. The owner has also visually checked Sequence in Night Mode and at a narrow screen width and reports that both work; the client/version were not recorded. Broader WebView-specific behavior remains open.
- Collection parsing/appearance, diagnostics overlay, and Hint behavior retain their own manual QA items. Do not infer their acceptance from Sequence testing.

### Visual and interaction polish

- At the later shared visual pass, revisit Sequence row/handle proportions and the active handle treatment. The owner noted that the handle's highlighted area looks too tall relative to the row; keep this as styling polish rather than mixing it into the drag-runtime fix.
- Component labels and diagnostics are currently English-only. Localization should be considered only when it becomes a product requirement.
- Preserve the subtle active-section marker and the green Back result-focus marker; these communicate navigation state and should not be removed as generic decoration.
- The Back result views show correctness per item/position; score/scheduler integration is outside the present product boundary.
- Sequence currently represents one ordered list of text labels. Multiple sequences, ties/equivalent answers, rich media rows, and per-note CardConfig overrides remain optional future capabilities, not blockers for the first implementation.

### Documentation

**Resolved in PR #58:** Sequence was added to the top-level README example index; pre-implementation Activity/Sequence documents were labeled as historical; the SQL example now distinguishes logical clause-processing order from statement syntax; and the Universal Content Model is labeled as research rather than an accepted schema/runtime contract.

## Product boundaries to preserve

- Do not merge Categorize and Sequence into a universal Activity Engine.
- Do not introduce a plugin framework, dynamic UI, server, or runtime dependency for these fixes.
- Keep Component Mode and Custom HTML Mode intact.
- Keep note-content authoring/import, APKG/TSV generation, GUID/note identity processing, and media packaging outside scope unless the product owner explicitly changes that scope.
- Any future Activity type should preserve the separate domain models and receive targeted validation of its own changed paths. An exhaustive cross-client matrix for existing components is not a prerequisite for unrelated work.

## Current audit disposition

- **P1 stabilization:** complete. PRs #50–#56 delivered the public action API, stronger synchronous signatures, scoped design tokens, shared attempt persistence, shared table tokenization, and wheel/package verification.
- **P2 Activity stabilization:** complete for the identified drag lifecycle, navigation, persistence, scroll, and UI-test issues. PRs #57–#66 delivered the targeted fixes and tests.
- **Field-content validation:** completed and merged in PR #73. Consumer capability validation rejects descriptors on unsupported raw fields (such as a Regex Input pattern), with a regression test and an updated architecture reference.
- **Hint default:** completed and merged in PR #72. Progressive Hint levels preserve source order by default, with explicit `order: "random"` still available.
- **Deferred work:** Sequence handle proportions and the remaining Editorial token review belong in one later styling pass. Collection, Diagnostics, Hint, and deeper WebView checks are targeted to active feature changes or reported defects, not open-ended completion criteria.

**Audit conclusion — CLOSED 2026-12-19:** no architecture rewrite is warranted. The remaining field-content validation fix (#73) and Hint default change (#72) are both merged into `dev`, with CI passing. P1/P2 technical stabilization is complete. Sequence handle proportions and the broader Editorial visual review move to the separate Visual Polish phase; Collection, Diagnostics, Hint, and deeper WebView checks remain targeted QA, not open audit gates.
