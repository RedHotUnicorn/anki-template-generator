# Follow-up register

The post-Activity technical stabilization audit was closed on 2026-12-19. This file tracks the work that remains; completed stabilization items are recorded in [the audit](docs/plans/POST_ACTIVITY_ARCHITECTURE_AUDIT.md).

## Completed phase — Visual Polish

- [x] Align Sequence row/handle proportions and unify selected/focus treatment (PRs #75 and #76).
- [x] Align shared Editorial typography, control states, palette contrast, radii, and built-in component outer spacing (PRs #76, #80, and #83).
- [x] Preserve the active-section indicator and the green Back result-focus marker during visual changes.
- [x] Respect the system `prefers-reduced-motion` setting for nonessential Editorial transitions (PR #84).
- [x] Owner visual spot-check: Component Mode looks normal; Night Mode and narrow-screen layout work (owner confirmation, 2026-12-19).

The code review found all 55 semantic color tokens have Night Mode overrides, component styles contain no standalone palette literals, and responsive overrides are limited to the card shell, Activity, and Sequence. Visual Polish was closed after the owner's confirmation of Component Mode, Night Mode, and narrow-screen appearance. This was a focused visual review, not a claim that the full Anki client matrix has passed.

## Active phase — Visual Redesign

The Visual Redesign target brief and research-backed principles were documented and merged in PR #88. The agreed direction is **Editorial / Reading Interface with selective soft surfaces**: open reading sections by default, stronger surfaces only for meaningful groups and interactions, and one shared hierarchy across Front and Back.

PR #86's shared repeatable-list control rail is already merged. Treat it as the first implementation experiment, not as the final approved design.

**Delivery goal: finish with a coherent set of generated, usable Anki card types—not a collection of design prototypes.** Concept A is the first production target. Each family is completed as a working card before moving on; shared visual rules are applied incrementally, without forcing a universal composition.

### Delivery roadmap

- [ ] **Phase 0 — Close Concept A composition proof points.** Verify metadata empty states, role-derived prominence, and whether adjacent Definition/Example components can form a coherent lexical core through theme-level styling. Stress-test alternative/missing metadata, short and long Terms, independent Definition/Example lists, optional Rich Content, and narrow screens. Add no structural extension unless a concrete failure proves it necessary. Finish with one contained Anki review.
- [ ] **Phase 1 — Deliver Vocabulary Starter.** Move the accepted Lexicographic Entry composition from the Design Lab into the supported production theme/generation path. Use existing components, schema, and composition mechanisms wherever possible. Acceptance: generated Front/Back work with representative real Anki fields; optional/missing content behaves correctly; existing interactions and answer-scroll behavior remain intact; phone/desktop and Light/Night Mode receive targeted review.
- [ ] **Phase 2 — Consolidate the shared visual foundation.** Refine semantic tokens and reusable CSS patterns in the existing theme architecture, separating portable semantic roles/states from Editorial-specific typography, surfaces, and composition. Apply only patterns demonstrated by the first production card; do not build a new theme runtime or plugin API. Acceptance: Vocabulary Starter remains visually and behaviorally stable.
- [ ] **Phase 3 — Deliver Collection.** Design its structured, scan-friendly composition using the shared foundation while preserving row/value relationships and existing parsing. Acceptance: generated Collection card works with representative structured data and narrow-screen layout.
- [ ] **Phase 4 — Deliver Categorize.** Design the interactive workspace around categories, available items, selection/placement, and result states. Keep its existing implementation distinct. Acceptance: generated card preserves current interaction behavior and has clear touch, focus, selected, and result states.
- [ ] **Phase 5 — Deliver Sequence.** Design the ordered-list composition around order, move affordances, active/dragged states, and usable scrolling. Keep its existing implementation distinct. Acceptance: generated card preserves sequence behavior and remains usable on narrow screens.
- [ ] **Phase 6 — Complete supporting components.** Review Hint, Regex Input/answer checking, and Rich Content in their actual card contexts. Avoid inventing one composition for all three: Hint is progressive disclosure, Regex Input is answer entry/feedback, Rich Content is a host for user-supplied HTML/media. Acceptance: each supported scenario is usable and does not disrupt its containing card.
- [ ] **Phase 7 — Integrated release review.** Review the completed card families together for visual consistency and regressions. Confirm generation, representative real-field content, desktop/mobile, and Light/Night Mode. Run only relevant automated/manual checks; do not make the full client matrix a prerequisite for unrelated changes.

### Delivery rules

- Work one production family at a time. A phase is not complete when a mockup looks good; it is complete when the generated Anki card works against its acceptance criteria.
- Each implementation PR should have a narrow scope, identify affected families/behaviors, and include targeted automated checks. The owner performs the contained Anki review when runtime rendering or interaction is involved.
- Preserve established schema, field parsing, Front/Back ordering, User Action slot mappings, focus/selected semantics, Anki answer-scroll behavior, reduced-motion support, and 44px minimum interactive targets unless a separate product decision explicitly changes them.
- Reuse the shared visual contract, not Concept A's reading layout. Collection, Categorize, and Sequence retain task-specific compositions.
- Do not combine visual delivery with configuration cleanup, broad refactors, or speculative abstractions.
- **Immediate next implementation milestone after this roadmap:** Phase 0, Concept A proof-point closure. Phase 1 follows directly; do not start a broad shared-CSS rewrite first.

Preserve established component behavior, schema, field parsing, Front/Back ordering, User Action slot mappings, focus/selected semantics, Anki answer-scroll behavior, reduced-motion support, and 44px minimum interactive targets unless a separate product decision explicitly changes them. The detailed specification and references are in [Visual Redesign](docs/plans/VISUAL_REDESIGN.md).

## Targeted QA — only when relevant

Collection parsing/appearance, the Diagnostics overlay, and Hint behavior retain manual procedures in [Testing](docs/TESTING.md). Run the relevant procedure when changing that feature or investigating a reported defect. Deeper WebView/client-specific checks are likewise targeted; the full client matrix is not a prerequisite for unrelated visual slices.

## Deliberately deferred

- Audit and simplify the configuration surface after the visual composition is established. Look for redundant or derivable options (for example, whether `show_label` can be inferred from the presence of `label`). Preserve an option only when it supports a distinct, real use case; do not combine this cleanup with the current design-composition review.

- Extract duplicated Activity/Sequence DOM helpers only when a third concrete caller or a clear maintenance benefit appears.
- Split large modules only at demonstrated responsibility seams, not by line count.
- Keep Categorize and Sequence as distinct Activity implementations; do not introduce a generic Activity Engine.
- Multiple Sequence lists, richer Sequence rows, localization, additional Activity types, and a Preview Engine remain product decisions for a later prioritization pass.
