# Follow-up register

## Active phase — Component Mode v4

- [x] Publish the machine-readable v4 JSON Schema and canonical examples.
- [x] Separate the example tree into `examples/v3/` and `examples/v4/`; keep all v3 examples intact and give each v4 configuration matching raw `note-fields.json` values.
- [x] Model Select as the one-source case of Relation; keep legacy Collection and standalone Select/Categorize out of v4.
- [x] Restore automatic GitHub Actions triggers for pushes and pull requests targeting `dev` after the repository became public.
- [x] Add standard-library configuration-time semantic validation for field references, Shape compatibility, Table descriptors, task/result pairing, Randomized Cloze pairing, Presentation references, and CardConfig field separation.
- [x] Formally validate the Draft 2020-12 schema against its meta-schema and all eight canonical fixtures in CI using test-only `jsonschema`; no runtime dependency is added.
- [x] Implement the standalone Shape-aware Scalar/List/Table parser and note-data validation: strict Table row widths and typed values, Relation pool ID uniqueness and expected-pair integrity, and finite unique Reorder positions. This normalized note-data API remains separate from CLI template generation.
- [x] Define the normalized field-data model and CardConfig resolver. V4 supports per-field List/Table parser-separator overrides only; invalid entries fall back to template defaults with diagnostics. Component-specific overrides remain unsupported until their v4 contracts are defined.
- [x] Implement the generic Content renderer and Presentation runtime for regular Anki HTML: Scalar pass-through, HTML-aware List rendering, typed text-output Tables, List All/Limit/Expand/Step, and Table sorting/show_columns. The renderer/runtime are integrated into v4 CLI generation and covered by Python/Node tests.
- [x] Implement the Component Mode v4 Relation renderer/runtime: single-source Select and multi-source many-to-many, both directions, ID-resolved distractors, persisted pair attempts, and set-based Back evaluation. CLI generation and Python/Node tests are in place; dedicated Editorial styling is provided by the Editorial theme.
- [x] Implement the Component Mode v4 Reorder renderer/runtime: numeric canonical order, shuffled source-row IDs, persisted ordered attempts, focus-versus-move controls, drag/keyboard interaction, and per-position Back evaluation. CLI generation and Python/Node tests are in place; dedicated Editorial styling remains separate.
- [x] Implement the standalone Component Mode v4 Answer/Regex renderer/runtime: optional random Prompt List selection, text input, Scalar regex validation over the entire response, guarded prompt/answer persistence, and Back restoration/evaluation. CLI integration and full theme assembly remain separate.
- [x] Implement the Component Mode v4 Reveal renderer/runtime: progressive List disclosure, original/random ordering, stop/cycle behavior, previous/next actions, and card-scoped Editorial CSS. CLI generation and theme-manifest integration are in place.
- [x] Implement the Native Cloze adapter and Randomized Cloze selection/restoration, including the native Cloze filter, random alternative selection/restoration, and consistent ordinal validation.
- [x] Add the manifest-backed v4 Theme discovery and scoped stylesheet composition API; integrate it into the v4 CLI generation path. Editorial is the only registered theme.
- [x] Integrate v4 validation, rendering, dependency-aware runtime assembly, manifest-backed Editorial CSS, and template packaging into the CLI. `generate-all` skips the `note-fields.json` test fixtures.
- [x] Add the Editorial v4 Content stylesheet for Scalar/List/Table content, role hierarchy, and List Presentation controls.
- [x] Add dedicated Editorial v4 styling for Relation: Front selection, multi-source Overview, and Back result states.
- [x] Add dedicated Editorial v4 styling for Reorder: Front ordered rows and drag handles, plus Back position-by-position evaluation.
- [x] Add the shared Editorial v4 Cloze stylesheet for native cloze spans and Randomized Cloze output; cover manifest loading and generated bundles.
- [ ] Complete owner-led Anki Desktop and AnkiMobile checks for the generated v4 card families.
- [ ] **Manually verify PR #183 in Anki Desktop and AnkiMobile.** PR #183 was merged into `dev` on 2026-12-24 and its automated checks passed, but the project owner has not yet tested the merged result in Anki.
  - Generate `examples/v4/01-vocabulary/template.json` and install the bundle in a separate Anki profile.
  - Record Anki Desktop version and OS; check Front/Back, Light/Night Mode, and a narrow/mobile-sized layout.
  - Verify Left/Right for active step List navigation, Shift+Up/Down for section navigation, and R/P for audio replay.
  - Verify User Actions 1–6: audio replay, section previous/next, active List previous/next, and diagnostics.
  - Check first/last item boundaries, active section after scrolling, and that hidden List audio is skipped.
  - Repeat the relevant checks in AnkiMobile and record version/device.
  - Record any failures before marking the item complete.

See [v4 interaction and client QA](docs/TESTING.md#component-mode-v4-interaction-and-client-qa).

The v4 contract is intentionally breaking. Schema-v3 and schema-v4 Component Mode templates use separate generation paths; Custom HTML remains separate. Old Collection is retired legacy and is not part of v4.

The post-Activity technical stabilization audit was closed on 2026-12-19. This file tracks the work that remains; completed stabilization items are recorded in [the audit](docs/plans/POST_ACTIVITY_ARCHITECTURE_AUDIT.md).

## Post-PR #134 maintenance — 2026-12-22

- [x] Update Wheel Smoke to use the canonical v3 examples `03-text-rich`, `06-categorize`, and `07-reorder` under `examples/v3/`.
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

Collection is retired from active product scope. Its old v3 implementation is legacy only; it is not part of v4 and does not require a replacement component. Relation covers the Select/Categorize interaction family.

The previously reported no-JavaScript source exposure was fixed in PR #136: the field value is carried separately from the visible list, and a missing source carrier leaves the Collection view empty while reporting a diagnostic. There is no outstanding high-priority fail-open fix from that issue. Run Collection checks only when changing or investigating this legacy component.

## Completed phase — Visual Redesign / Editorial

The Visual Redesign target brief and research-backed principles were documented and merged in PR #88. The agreed direction is **Editorial / Reading Interface with selective soft surfaces**: open reading sections by default, stronger surfaces only for meaningful groups and interactions, and one shared hierarchy across Front and Back.

PR #86's shared repeatable-list control rail is already merged. Treat it as the first implementation experiment, not as the final approved design.

**Delivery goal: finish with a coherent set of generated, usable Anki card types—not a collection of design prototypes.** Concept A is the first production target. Each family is completed as a working card before moving on; shared visual rules are applied incrementally, without forcing a universal composition.

### Delivery roadmap

- [x] **Phase 0 — Close Concept A composition proof points.** Verified generic metadata states, role-derived prominence, and the lexical core using existing independent Definition/Example arrays and theme styling. The owner completed the contained Anki review on 2026-12-21; no structural extension was needed.
- [x] **Phase 1 — Deliver Vocabulary Starter.** The accepted Lexicographic Entry composition is in the production Editorial CSS and generated card path. The owner accepted the generated vocabulary card after PR #116 corrected CSS scope selectors.
- [x] **Phase 2 — Consolidate the shared visual foundation.** PR #119 separated Lexicographic Entry into ordered CSS modules while preserving shared Editorial assets and generated stylesheet behavior.
- [x] **Phase 3 — Retire Collection from active product scope.** The v3 implementation is legacy only; Collection is excluded from all v4 design and examples. The previous no-JavaScript exposure issue was fixed in PR #136.
- [x] **Phase 4 — Deliver Categorize.** Information architecture and Editorial visual harmonization are complete in PRs #123 and #124. The hierarchy, multi-select relation semantics, distinct focus/selection states, and existing runtime behavior are preserved.
- [x] **Phase 5 — Deliver Sequence.** Editorial visual harmonization is complete in PR #125. Open ordered rows, the distinct drag handle, horizontal focus treatment, position comparison, and mobile result clearance are preserved.
- [x] **Hint manual QA.** The owner confirmed in Anki on 2026-12-22 that the Editorial reveal row, navigation, and final disabled state work normally.
- [x] **Phase 6 — Complete supporting components.** Hint was manually confirmed in Anki on 2026-12-22. The owner has also confirmed Regex Input and Rich Content in Anki; their targeted checks are recorded as complete. Retain the procedures in `docs/TESTING.md` as regression recipes when those components change, not as pending QA.

- [x] **Phase 7 — Integrated Editorial release review (source-level).** The retained families (Basic Text, Native Cloze, Vocabulary/Repeatable/Hint, Regex Input, Categorize, and Sequence) were reviewed together across their example configs, renderers, scoped CSS, runtime assembly, accessibility hooks, and focused automated coverage. The results are in [Integrated Editorial Review](docs/plans/INTEGRATED_EDITORIAL_REVIEW.md). No source-level release blocker or immediate CSS/runtime change was identified. Existing owner-confirmed Anki checks are recorded; this is not a claim that every client/version combination has passed a full matrix.

### Delivery rules

- Work one production family at a time. A phase is not complete when a mockup looks good; it is complete when the generated Anki card works against its acceptance criteria.
- Each implementation PR should have a narrow scope, identify affected families/behaviors, and include targeted automated checks. The owner performs the contained Anki review when runtime rendering or interaction is involved.
- Preserve established schema, field parsing, Front/Back ordering, User Action slot mappings, focus/selected semantics, Anki answer-scroll behavior, reduced-motion support, and 44px minimum interactive targets unless a separate product decision explicitly changes them.
- Reuse the shared visual contract, not Concept A's reading layout. Relation and Reorder remain distinct task models with their own UI compositions. Collection is retired and excluded.
- Do not combine visual delivery with configuration cleanup, broad refactors, or speculative abstractions.
- **Closure:** the source-level Editorial integration review is complete and recorded in [Integrated Editorial Review](docs/plans/INTEGRATED_EDITORIAL_REVIEW.md). The first Editorial theme is a completed direction. Retro / Brutalist remains a separate future theme and does not block the v4 schema work.

The detailed behavior-preservation requirements and design references are in [Visual Redesign](docs/plans/VISUAL_REDESIGN.md).

## Targeted QA — only when relevant

The Collection procedures are retained only for targeted maintenance of the frozen legacy component. Hint, Regex Input, Rich Content, Categorize, and Sequence procedures are regression references: repeat only the affected checks when their implementation changes or a concrete defect is reported. Deeper WebView/client-specific checks are targeted; the full client matrix is not a prerequisite for unrelated work.

## Deliberately deferred

- **Retired legacy component — Collection.** It is excluded from active work and from v4. Do not design a one-to-one replacement for it. A v3 legacy implementation may remain in the repository temporarily, but it does not constrain the breaking v4 model. Relation, not Collection, is the v4 model for Select and multi-source categorization.
- Audit and simplify the configuration surface after the visual composition is established. Look for redundant or derivable options (for example, whether `show_label` can be inferred from the presence of `label`). Preserve an option only when it supports a distinct, real use case; do not combine this cleanup with the current design-composition review.

- Extract duplicated Activity/Sequence DOM helpers only when a third concrete caller or a clear maintenance benefit appears.
- Split large modules only at demonstrated responsibility seams, not by line count.
- Keep Relation and Reorder as distinct task models; do not introduce a universal Activity Engine.
- Multiple Sequence lists, richer Sequence rows, localization, additional Activity types, and a Preview Engine remain product decisions for a later prioritization pass.

