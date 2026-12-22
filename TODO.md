# Follow-up register

The post-Activity technical stabilization audit was closed on 2026-12-19. This file tracks the work that remains; completed stabilization items are recorded in [the audit](docs/plans/POST_ACTIVITY_ARCHITECTURE_AUDIT.md).

## Post-PR #134 maintenance — 2026-12-22

- [x] Update Wheel Smoke to use the canonical numbered examples `03-text-rich`, `06-categorize`, and `07-reorder`.
- [x] Point Theme Preview to the archived Concept A configuration and remove the obsolete Design Lab path ignore.
- [x] Correct the Regex test-note patterns and the renamed `CityCategories` reference.
- [x] Align Sequence stylesheet assertions, Sequence's example path, and Theme Preview's generate-all test with the current CSS and seven canonical examples.
- [x] Point the baseline refresh script at the maintained Component Mode test fixture instead of the removed public example path.
- [ ] Review and deliberately refresh `tests/fixtures/baseline/sha256.json`. The shared repeatable runtime changed in the Collection fix; the Term-only stylesheet digest is also out of date relative to current CSS and needs a separate generated-output review.
- [x] Remove the obsolete duplicate lowercase `todo.md`; this `TODO.md` is the single follow-up register.
- [x] Close the old native-Cloze follow-up: the `cloze` component emits Anki's native `{{cloze:Field}}` filter, and canonical example `02-cloze-native` exercises it.
- [x] Temporarily disable automatic GitHub Actions triggers because the repository's Actions minutes are exhausted. Unit tests and Wheel Smoke remain available through manual `workflow_dispatch`; restore automatic `pull_request` / `push` triggers when the quota is available.

## Completed phase — Visual Polish

- [x] Align Sequence row/handle proportions and unify selected/focus treatment (PRs #75 and #76).
- [x] Align shared Editorial typography, control states, palette contrast, radii, and built-in component outer spacing (PRs #76, #80, and #83).
- [x] Preserve the active-section indicator and the green Back result-focus marker during visual changes.
- [x] Respect the system `prefers-reduced-motion` setting for nonessential Editorial transitions (PR #84).
- [x] Owner visual spot-check: Component Mode looks normal; Night Mode and narrow-screen layout work (owner confirmation, 2026-12-19).

The code review found all 55 semantic color tokens have Night Mode overrides, component styles contain no standalone palette literals, and responsive overrides are limited to the card shell, Activity, and Sequence. Visual Polish was closed after the owner's confirmation of Component Mode, Night Mode, and narrow-screen appearance. This was a focused visual review, not a claim that the full Anki client matrix has passed.

## High-priority maintenance follow-up

- [ ] **Make Collection fail closed when JavaScript does not execute.** The current renderer places the raw delimited field value inside the visible Collection container and JavaScript replaces it only after parsing. If JavaScript is disabled or fails before initialization, Front can expose the source table, including Boolean answer flags. Move the source into an inert carrier, render only after successful parsing, and leave the visible area empty or neutral on failure. Preserve schema v3, the current passive Collection contract, selection/order behavior, and `show_columns` semantics.

## Active phase — Visual Redesign

The Visual Redesign target brief and research-backed principles were documented and merged in PR #88. The agreed direction is **Editorial / Reading Interface with selective soft surfaces**: open reading sections by default, stronger surfaces only for meaningful groups and interactions, and one shared hierarchy across Front and Back.

PR #86's shared repeatable-list control rail is already merged. Treat it as the first implementation experiment, not as the final approved design.

**Delivery goal: finish with a coherent set of generated, usable Anki card types—not a collection of design prototypes.** Concept A is the first production target. Each family is completed as a working card before moving on; shared visual rules are applied incrementally, without forcing a universal composition.

### Delivery roadmap

- [x] **Phase 0 — Close Concept A composition proof points.** Verified generic metadata states, role-derived prominence, and the lexical core using existing independent Definition/Example arrays and theme styling. The owner completed the contained Anki review on 2026-12-21; no structural extension was needed.
- [x] **Phase 1 — Deliver Vocabulary Starter.** The accepted Lexicographic Entry composition is in the production Editorial CSS and generated card path. The owner accepted the generated vocabulary card after PR #116 corrected CSS scope selectors.
- [x] **Phase 2 — Consolidate the shared visual foundation.** PR #119 separated Lexicographic Entry into ordered CSS modules while preserving shared Editorial assets and generated stylesheet behavior.
- [ ] **Phase 3 — Complete Collection's current visual pass.** The production CSS implementation now applies the approved direction: open typed-record rows, a quiet numeric gutter, serif text, compact semantic + / − source-data markers, and no Back-side inset panel. Collection retains its task-specific composition rather than inheriting the Lexicographic heading grid. Parsing, selection, ordering, Front/Back restoration, typed-cell meanings, markup, and runtime are unchanged. The phase remains open until the owner completes the targeted Anki visual review.
- [x] **Phase 4 — Deliver Categorize.** Information architecture and Editorial visual harmonization are complete in PRs #123 and #124. The hierarchy, multi-select relation semantics, distinct focus/selection states, and existing runtime behavior are preserved.
- [x] **Phase 5 — Deliver Sequence.** Editorial visual harmonization is complete in PR #125. Open ordered rows, the distinct drag handle, horizontal focus treatment, position comparison, and mobile result clearance are preserved.
- [x] **Hint manual QA.** The owner confirmed in Anki on 2026-12-22 that the Editorial reveal row, navigation, and final disabled state work normally.
- [ ] **Phase 6 — Complete supporting components.** Hint's Editorial styling and targeted Anki QA are complete. Remaining work: verify Regex Input's Front input/focus state and Back answer/correctness patterns in Anki, then review Rich Content as a host for user-supplied HTML/media. Avoid forcing one composition on either. Acceptance: each supported scenario is usable and does not disrupt its containing card.
- [ ] **Phase 7 — Integrated Editorial release review.** Review all retained component families together for consistency and regressions. Confirm generation, representative real-field content, desktop/mobile, and Light/Night Mode. Include a focused accessibility pass for heading order, visible focus, contrast, and control labels. Resolve the future Collection direction before declaring its long-term design settled. Run only relevant automated/manual checks; do not make the full client matrix a prerequisite for unrelated changes.

### Delivery rules

- Work one production family at a time. A phase is not complete when a mockup looks good; it is complete when the generated Anki card works against its acceptance criteria.
- Each implementation PR should have a narrow scope, identify affected families/behaviors, and include targeted automated checks. The owner performs the contained Anki review when runtime rendering or interaction is involved.
- Preserve established schema, field parsing, Front/Back ordering, User Action slot mappings, focus/selected semantics, Anki answer-scroll behavior, reduced-motion support, and 44px minimum interactive targets unless a separate product decision explicitly changes them.
- Reuse the shared visual contract, not Concept A's reading layout. Collection, Categorize, and Sequence retain task-specific compositions.
- Do not combine visual delivery with configuration cleanup, broad refactors, or speculative abstractions.
- **Immediate next technical milestone:** fix Collection's no-JavaScript source exposure as described above. Preserve schema v3 and the current Collection behavior. Then resume Phase 6 with Regex Input Anki QA and Rich Content review; Hint is already accepted. Collection's targeted visual review remains open in Phase 3. Do not remove Collection or change its data/runtime contract.

The detailed behavior-preservation requirements and design references are in [Visual Redesign](docs/plans/VISUAL_REDESIGN.md).

## Targeted QA — only when relevant

Collection parsing/appearance, the Diagnostics overlay, and Hint behavior retain manual procedures in [Testing](docs/TESTING.md). Run the relevant procedure when changing that feature or investigating a reported defect. Deeper WebView/client-specific checks are likewise targeted; the full client matrix is not a prerequisite for unrelated visual slices.

## Deliberately deferred

- **Future product idea — reconsider Collection as a first-class component.** Collection currently reads typed table rows, samples/sorts them, and displays typed values; it does not capture or evaluate a learner's answer. Its current examples may be better expressed as Activities: SQL ordering is already covered by Sequence, while Structured Choices should be reconsidered as a genuine multi-choice exercise (potentially using or informing Categorize rather than duplicating its relation model). A future design could retain typed-table parsing as a shared data-source capability while removing the dedicated `collection` component. Do not assume existing Categorize is automatically the right replacement: first define the single/multi-choice learner answer model, Front interaction, persisted attempt, and Back evaluation, then compare it with Categorize's many-to-many relation model. This is an idea for a later product/architecture decision, not an accepted removal: keep current Collection behavior, schema, examples, and compatibility intact until a replacement is designed and the owner explicitly approves deprecation.


- Audit and simplify the configuration surface after the visual composition is established. Look for redundant or derivable options (for example, whether `show_label` can be inferred from the presence of `label`). Preserve an option only when it supports a distinct, real use case; do not combine this cleanup with the current design-composition review.

- Extract duplicated Activity/Sequence DOM helpers only when a third concrete caller or a clear maintenance benefit appears.
- Split large modules only at demonstrated responsibility seams, not by line count.
- Keep Categorize and Sequence as distinct Activity implementations; do not introduce a generic Activity Engine.
- Multiple Sequence lists, richer Sequence rows, localization, additional Activity types, and a Preview Engine remain product decisions for a later prioritization pass.

