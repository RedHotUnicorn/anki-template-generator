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

**Current milestone: finish the focused Concept A composition review, then define a reusable visual foundation that supports multiple themes and distinct task-specific compositions.**

- [x] Record the first whole-card Editorial Design Lab and its observed limitations (PRs #92–#96).
- [x] Preserve Anki/community/design references and evidence-aware learning-science findings with explicit inspection/transfer limits.
- [x] Replace the previous surface-only A/B task with an updated Vocabulary Card Redesign brief.
- [x] Create three materially different static Front/Back concepts using the same sample values (Lexicographic Entry, Context in Use, Lexical Study Record).
- [x] Owner selected **A — Lexicographic Entry** as the preferred visual direction, conditional on generic data mapping and extensible composition; this is not approval of a hardcoded renderer.
- [x] Document the configuration boundary: Anki fields provide values; template JSON maps generic components and metadata positions; the theme owns presentation defaults; optional CardConfig remains a narrow per-note override.
- [x] Draft Concept A with configurable metadata slots and representative flat Front/Back component arrays (PR #98).
- [x] Map the initial composition to existing Header and component arrays; record the remaining proof points: metadata empty states and theme-level grouping of adjacent Definition/Example components (PR #98).
- [x] Record role-based prominence defaults as a design hypothesis, independent of component order and without a new schema option (PR #98).
- [x] Owner accepts the overall Concept A / shared-foundation direction; remaining active-section visual defects are parked for a separate focused follow-up.
- [ ] Complete the focused Concept A proof points: metadata empty states, role-derived prominence, and theme-level grouping of adjacent Definition/Example components.
- [ ] Verify missing metadata behavior and whether adjacent Definition/Example components can form a coherent lexical core through theme-level styling alone.
- [ ] Stress-test the composition with alternative metadata fields, missing metadata, short/long terms, independent Definition/Example lists, optional Rich Content, and narrow-screen layout.
- [ ] Decide whether any concrete reusable grouping requirement justifies a minimal generic structural extension. Do not introduce a dictionary-specific component or nested layout DSL without proof.
- [ ] Finish the representative Concept A data/content stress test and contained Anki review; do not reopen accepted checks without a concrete defect.
- [ ] Define the theme-agnostic visual contract separately from Editorial's concrete visual decisions.
- [ ] Refine semantic tokens and reusable CSS patterns within the existing theme architecture; keep Editorial typography, surfaces, and composition choices in the Editorial theme.
- [ ] Apply the shared foundation incrementally to content, structured, and interactive component families while preserving each family's task-specific composition and behavior.
- [ ] Validate only representative affected scenarios after each visual slice, including narrow-screen and Light/Night Mode behavior.


Preserve established component behavior, schema, field parsing, Front/Back ordering, User Action slot mappings, focus/selected semantics, Anki answer-scroll behavior, reduced-motion support, and 44px minimum interactive targets unless a separate product decision explicitly changes them. The detailed specification and references are in [Visual Redesign](docs/plans/VISUAL_REDESIGN.md).

## Targeted QA — only when relevant

Collection parsing/appearance, the Diagnostics overlay, and Hint behavior retain manual procedures in [Testing](docs/TESTING.md). Run the relevant procedure when changing that feature or investigating a reported defect. Deeper WebView/client-specific checks are likewise targeted; the full client matrix is not a prerequisite for unrelated visual slices.

## Deliberately deferred

- Audit and simplify the configuration surface after the visual composition is established. Look for redundant or derivable options (for example, whether `show_label` can be inferred from the presence of `label`). Preserve an option only when it supports a distinct, real use case; do not combine this cleanup with the current design-composition review.

- Extract duplicated Activity/Sequence DOM helpers only when a third concrete caller or a clear maintenance benefit appears.
- Split large modules only at demonstrated responsibility seams, not by line count.
- Keep Categorize and Sequence as distinct Activity implementations; do not introduce a generic Activity Engine.
- Multiple Sequence lists, richer Sequence rows, localization, additional Activity types, and a Preview Engine remain product decisions for a later prioritization pass.
