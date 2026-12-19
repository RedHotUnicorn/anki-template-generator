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

**Current milestone: compare two coherent Back compositions on identical note data before changing the production theme.**

- [x] Record whole-card design principles, component-family treatments, Anki constraints, accessibility requirements, and implementation guardrails (PR #88).
- [x] Record findings from the Vocabulary Starter screenshot, including nested surfaces, oversized controls, hidden heading space, and accumulated spacing (PR #88).
- [x] Prepare an isolated whole-card Vocabulary Starter concept with a single Literata treatment, open Meaning/Example sections, one Mnemonic surface, compact Hint, and a shared local-control treatment (PR #92).
- [x] Fix the old lab's Mnemonic wrapper selector and preserve the Back active-section marker after experimental surface resets (PR #93).
- [x] Prepare two Back concepts using identical fields, content order, Front, components, User Actions, and interactions (PR #94).
- [ ] Review Editorial Dictionary A and Study Sheet B on the same note: compare the full Back composition, not isolated CSS details.
- [ ] Verify that `‹ / ›` and `Show more` stay in the section-heading row, use muted secondary styling, and retain 44px touch targets.
- [ ] Verify the active-section marker on Back while moving between components and while stepping/expanding the active list.
- [ ] Review both concepts at desktop and narrow-phone widths, in Light and Night Mode; choose a preferred Back composition or record the structural changes needed.
- [ ] Decide which composition rules should become shared Editorial design foundations; do not copy experimental CSS wholesale into production.
- [ ] Create target layouts for the remaining representative scenarios: Rich Content/media, Collection, and Categorize/Sequence.
- [ ] Review the representative layouts together and agree on the shared direction before broad production CSS changes.
- [ ] Translate the approved direction into shared design tokens and reusable component patterns.
- [ ] Implement the approved design in small, reviewable component-family slices.

Preserve established component behavior, schema, field parsing, Front/Back ordering, User Action slot mappings, focus/selected semantics, Anki answer-scroll behavior, reduced-motion support, and 44px minimum interactive targets unless a separate product decision explicitly changes them. The detailed specification and references are in [Visual Redesign](docs/plans/VISUAL_REDESIGN.md).

## Targeted QA — only when relevant

Collection parsing/appearance, the Diagnostics overlay, and Hint behavior retain manual procedures in [Testing](docs/TESTING.md). Run the relevant procedure when changing that feature or investigating a reported defect. Deeper WebView/client-specific checks are likewise targeted; the full client matrix is not a prerequisite for unrelated visual slices.

## Deliberately deferred

- Extract duplicated Activity/Sequence DOM helpers only when a third concrete caller or a clear maintenance benefit appears.
- Split large modules only at demonstrated responsibility seams, not by line count.
- Keep Categorize and Sequence as distinct Activity implementations; do not introduce a generic Activity Engine.
- Multiple Sequence lists, richer Sequence rows, localization, additional Activity types, and a Preview Engine remain product decisions for a later prioritization pass.
