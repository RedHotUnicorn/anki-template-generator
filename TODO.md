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

**Current milestone: define and compare three genuinely different Vocabulary Starter information architectures before changing the production theme.**

- [x] Record the first whole-card Editorial Design Lab and its observed limitations (PRs #92–#96).
- [x] Preserve prior Anki/community/design references and add a checked reference index with inspection-status notes (`docs/research/VOCABULARY_CARD_DESIGN_RESEARCH.md`).
- [x] Record evidence-aware learning-science findings and their transfer limits.
- [x] Replace the previous two-variant surface-only A/B task with an updated Vocabulary Card Redesign brief (`docs/plans/VOCABULARY_CARD_REDESIGN_BRIEF.md`).
- [x] Create three materially different static Front/Back design artefacts: Lexicographic Entry, Context in Use, and Lexical Study Record (see docs/design/VOCABULARY_CONCEPT_REVIEW.md).
- [ ] Use the same representative note data in all three concepts; show independent Definition and Example lists without inventing 1:1 pairings.
- [ ] Compare the three concepts for answer clarity, use-in-context, additional information, perceived completeness, long/short content, mobile and Night Mode.
- [ ] Select or revise the information architecture with the owner before any production CSS/runtime/schema change.
- [ ] Map the approved concept to existing components first; raise any genuine data-model requirement separately.
- [ ] Build one contained Anki test beside the existing test type only after the visual direction is approved.
- [ ] Translate approved rules into shared tokens and component patterns, then implement in small production PRs.


Preserve established component behavior, schema, field parsing, Front/Back ordering, User Action slot mappings, focus/selected semantics, Anki answer-scroll behavior, reduced-motion support, and 44px minimum interactive targets unless a separate product decision explicitly changes them. The detailed specification and references are in [Visual Redesign](docs/plans/VISUAL_REDESIGN.md).

## Targeted QA — only when relevant

Collection parsing/appearance, the Diagnostics overlay, and Hint behavior retain manual procedures in [Testing](docs/TESTING.md). Run the relevant procedure when changing that feature or investigating a reported defect. Deeper WebView/client-specific checks are likewise targeted; the full client matrix is not a prerequisite for unrelated visual slices.

## Deliberately deferred

- Extract duplicated Activity/Sequence DOM helpers only when a third concrete caller or a clear maintenance benefit appears.
- Split large modules only at demonstrated responsibility seams, not by line count.
- Keep Categorize and Sequence as distinct Activity implementations; do not introduce a generic Activity Engine.
- Multiple Sequence lists, richer Sequence rows, localization, additional Activity types, and a Preview Engine remain product decisions for a later prioritization pass.
