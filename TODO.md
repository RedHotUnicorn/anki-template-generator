# Follow-up register

## Active phase — Component Mode v4

- [x] Publish the machine-readable v4 JSON Schema and canonical examples.
- [x] Model Select as the one-source case of Relation; remove Collection, Select, and Categorize as separate v4 task types.
- [x] Restore automatic GitHub Actions triggers for pushes and pull requests targeting `dev` after the repository became public.
- [ ] Implement v4 semantic validation and generation against [`Schema v4`](docs/SCHEMA_V4.md), then add focused parser/runtime tests.

The v4 contract is intentionally breaking. The current generator remains v3 until the v4 implementation replaces it; old Collection is not part of v4.

The post-Activity technical stabilization audit was closed on 2026-12-19. This file tracks the work that remains; completed stabilization items are recorded in [the audit](docs/plans/POST_ACTIVITY_ARCHITECTURE_AUDIT.md).

## Post-PR #134 maintenance — 2026-12-22

- [x] Update Wheel Smoke to use the canonical numbered examples `03-text-rich`, `06-categorize`, and `07-reorder`.
- [x] Point Theme Preview to the archived Concept A configuration and remove the obsolete Design Lab path ignore.
- [x] Correct the Regex test-note patterns and the renamed `CityCategories` reference.
- [x] Remove the obsolete duplicate lowercase `todo.md`; this `TODO.md` is the single follow-up register.
- [x] Close the old native-Cloze follow-up: the `cloze` component emits Anki's native `{{cloze:Field}}` filter, and canonical example `02-cloze-native` exercises it.
- [x] Restore automatic `push` / `pull_request` triggers for `dev` after the repository became public; keep `workflow_dispatch` for manual runs.

## Completed phase — Visual Polish

- [x] Align Sequence row/handle proportions and unify selected/focus treatment (PRs #75 and #76).
- [x] Align shared Editorial typography, control states, palette contrast, radii, and built-in component outer spacing (PRs #76, #80, and #83).
- [x] Preserve the active-section indicator and the green Back result-focus marker during visual changes.
- [x] Respect the system `prefers-reduced-motion` setting for nonessential Editorial transitions (PR #84).
- [x] Owner visual spot-check: Component Mode looks normal; Night Mode and narrow-screen layout work (owner confirmation, 2026-12-19).

The code review found all 55 semantic color tokens have Night Mode overrides, component styles contain no standalone palette literals, and responsive overrides are limited to the card shell, Activity, and Sequence. Visual Polish was closed after the owner's confirmation of Component Mode, Night Mode, and narrow-screen appearance. This was a focused visual review, not a claim that the full Anki client matrix has passed.

## Legacy/frozen component — Collection

Collection is retained temporarily for compatibility, but its future deactivation is now the intended direction. Do not add features, extend its visual design, or include it in the integrated Editorial release target. Keep the current schema v3 behavior and example available until a replacement/migration plan is approved.

The previously reported no-JavaScript source exposure was fixed in PR #136: the field value is carried separately from the visible list, and a missing source carrier leaves the Collection view empty while reporting a diagnostic. There is no outstanding high-priority fail-open fix from that issue. Run Collection checks only when changing or investigating this legacy component.

## Active phase — Visual Redesign

The Visual Redesign target brief and research-backed principles were documented and merged in PR #88. The agreed direction is **Editorial / Reading Interface with selective soft surfaces**: open reading sections by default, stronger surfaces only for meaningful groups and interactions, and one shared hierarchy across Front and Back.

PR #86's shared repeatable-list control rail is already merged. Treat it as the first implementation experiment, not as the final approved design.

**Delivery goal: finish with a coherent set of generated, usable Anki card types—not a collection of design prototypes.** Concept A is the first production target. Each family is completed as a working card before moving on; shared visual rules are applied incrementally, without forcing a universal composition.

### Delivery roadmap

- [x] **Phase 0 — Close Concept A composition proof points.** Verified generic metadata states, role-derived prominence, and the lexical core using existing independent Definition/Example arrays and theme styling. The owner completed the contained Anki review on 2026-12-21; no structural extension was needed.
- [x] **Phase 1 — Deliver Vocabulary Starter.** The accepted Lexicographic Entry composition is in the production Editorial CSS and generated card path. The owner accepted the generated vocabulary card after PR #116 corrected CSS scope selectors.
- [x] **Phase 2 — Consolidate the shared visual foundation.** PR #119 separated Lexicographic Entry into ordered CSS modules while preserving shared Editorial assets and generated stylesheet behavior.
- [x] **Phase 3 — Freeze Collection as legacy scope.** Its current schema v3 implementation, visual CSS, runtime, and example remain available for compatibility, but no further feature or visual work is planned before the future deactivation/migration decision. The no-JavaScript source exposure was fixed in PR #136. Collection is excluded from the retained-family release review.
- [x] **Phase 4 — Deliver Categorize.** Information architecture and Editorial visual harmonization are complete in PRs #123 and #124. The hierarchy, multi-select relation semantics, distinct focus/selection states, and existing runtime behavior are preserved.
- [x] **Phase 5 — Deliver Sequence.** Editorial visual harmonization is complete in PR #125. Open ordered rows, the distinct drag handle, horizontal focus treatment, position comparison, and mobile result clearance are preserved.
- [x] **Hint manual QA.** The owner confirmed in Anki on 2026-12-22 that the Editorial reveal row, navigation, and final disabled state work normally.
- [x] **Phase 6 — Complete supporting components.** Hint was manually confirmed in Anki on 2026-12-22. The owner has also confirmed Regex Input and Rich Content in Anki; their targeted checks are recorded as complete. Retain the procedures in `docs/TESTING.md` as regression recipes when those components change, not as pending QA.

- [x] **Phase 7 — Integrated Editorial release review (source-level).** The retained families (Basic Text, Native Cloze, Vocabulary/Repeatable/Hint, Regex Input, Categorize, and Sequence) were reviewed together across their example configs, renderers, scoped CSS, runtime assembly, accessibility hooks, and focused automated coverage. The results are in [Integrated Editorial Review](docs/plans/INTEGRATED_EDITORIAL_REVIEW.md). No source-level release blocker or immediate CSS/runtime change was identified. Existing owner-confirmed Anki checks are recorded; this is not a claim that every client/version combination has passed a full matrix.

### Delivery rules

- Work one production family at a time. A phase is not complete when a mockup looks good; it is complete when the generated Anki card works against its acceptance criteria.
- Each implementation PR should have a narrow scope, identify affected families/behaviors, and include targeted automated checks. The owner performs the contained Anki review when runtime rendering or interaction is involved.
- Preserve established schema, field parsing, Front/Back ordering, User Action slot mappings, focus/selected semantics, Anki answer-scroll behavior, reduced-motion support, and 44px minimum interactive targets unless a separate product decision explicitly changes them.
- Reuse the shared visual contract, not Concept A's reading layout. Categorize and Sequence retain task-specific compositions. Collection is frozen legacy scope and is excluded from new design work.
- Do not combine visual delivery with configuration cleanup, broad refactors, or speculative abstractions.
- **Immediate next milestone:** the source-level Editorial integration review is complete and recorded in [Integrated Editorial Review](docs/plans/INTEGRATED_EDITORIAL_REVIEW.md). Do not start a broad CSS/runtime refactor from this review; no blocking issue was found. The next design milestone is the separately planned Retro / Brutalist theme, which should begin only after the owner chooses to prioritize it.

The detailed behavior-preservation requirements and design references are in [Visual Redesign](docs/plans/VISUAL_REDESIGN.md).

## Targeted QA — only when relevant

The Collection procedures are retained only for targeted maintenance of the frozen legacy component. Hint, Regex Input, Rich Content, Categorize, and Sequence procedures are regression references: repeat only the affected checks when their implementation changes or a concrete defect is reported. Deeper WebView/client-specific checks are targeted; the full client matrix is not a prerequisite for unrelated work.

## Deliberately deferred

- **Planned future deactivation — Collection.** The owner intends to deactivate the dedicated `collection` component in a future migration. This is a direction, not permission to remove it now: keep its current schema v3 contract, implementation, and example functioning until a replacement and migration are designed and explicitly approved. SQL ordering is already represented by Sequence. Structured Choices needs a separate learner-facing Select task design (single-/multi-choice answer model, Front interaction, persisted attempt, and Back evaluation); do not assume Categorize is automatically the replacement. Shared typed-table parsing may remain useful independently of the Collection component.
- Audit and simplify the configuration surface after the visual composition is established. Look for redundant or derivable options (for example, whether `show_label` can be inferred from the presence of `label`). Preserve an option only when it supports a distinct, real use case; do not combine this cleanup with the current design-composition review.

- Extract duplicated Activity/Sequence DOM helpers only when a third concrete caller or a clear maintenance benefit appears.
- Split large modules only at demonstrated responsibility seams, not by line count.
- Keep Categorize and Sequence as distinct Activity implementations; do not introduce a generic Activity Engine.
- Multiple Sequence lists, richer Sequence rows, localization, additional Activity types, and a Preview Engine remain product decisions for a later prioritization pass.

