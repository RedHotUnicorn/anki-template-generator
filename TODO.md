# Follow-up register

## Active phase — v4 family design completion

> **ELI5 —** The v4 engine and both visual themes are in place. The next job is to make the individual card families feel finished in both themes, one family at a time.

### Delivered foundation

- [x] Implement the v4 Content, Relation, Reorder, Answer, Reveal, Native Cloze, and Randomized Cloze renderers/runtimes and canonical examples.
- [x] Register both v4 themes: Editorial and Aubade. Both provide styles for the current seven v4 feature IDs.
- [x] Integrate v4 validation, rendering, dependency-aware runtime assembly, theme CSS, and install-bundle generation into the CLI.
- [x] Wire v4 Content Step and Expand lists to active-list User Actions; update the Vocabulary and Reveal example bindings and the 06-reveal User Action slots (PRs #183 and #185).
- [x] Make Regex Input / Answer Reveal captions optional, add independent input placeholders, quiet Show more controls, and replace the platform-dependent Reorder glyph with a CSS grip (PR #185).
- [x] Keep automated Python/Node tests, generated-output hashes, and the Theme Preview screenshot checks aligned with the accepted changes.

### Completed owner verification

- [x] **Verify the merged v4 Vocabulary changes in Anki Desktop and AnkiMobile.** On 2026-12-24 the owner confirmed that the combined interaction and visual changes from PRs #183 and #185 work correctly in Anki. Client and application versions were not recorded.
- [ ] Verify the remaining v4 families in Anki as each family reaches its visual acceptance checkpoint. This is targeted QA, not a requirement to run a full client/version matrix before unrelated work.

### Next design and delivery steps

The family-by-family scope, visual states, deliverables, and acceptance criteria are in [V4 Family Design Roadmap](docs/plans/V4_FAMILY_DESIGN_ROADMAP.md).

1. **Relation — next.** Review Select and many-to-many concepts in Editorial and Aubade. Cover Front selection, focus versus selected state, question navigation, Overview, and Back result states before making CSS changes.
2. **Reorder.** Review Front ordering/drag/focus states and Back position-by-position evaluation in both themes.
3. **Answer.** Review prompt hierarchy, the quiet input/placeholder, focus, and Back feedback states.
4. **Reveal.** Review progressive disclosure, progress, stop/cycle behavior, and the terminal state.
5. **Cloze.** Review Native and Randomized Cloze together for typographic consistency while preserving their different rendering/runtime contracts.

For each family: approve the concept first, refine only its existing theme CSS, add Theme Preview coverage and stable visual baselines, then perform the relevant Anki checks. Do not redesign the accepted Vocabulary composition as part of this work.

### Separate technical follow-ups

- [x] Add direct v4 `audio.replay` integration coverage, including skipping audio inside hidden Content List items (PR #187; CI passed).
- [x] Add semantic validation for built-in interaction action names and task-scoped targets while preserving the `custom.<name>` extension point (PR #187; CI passed).
- [ ] Keep Native Cloze's lack of a discoverable section root as an explicit integration boundary. Consider a wrapper only for a demonstrated mixed-composition use case and only after testing Anki's native cloze substitution.

The v4 contract is intentionally breaking. Schema-v3 and schema-v4 Component Mode templates use separate generation paths; Custom HTML remains separate. Collection is retired legacy scope and is not part of v4.

The post-Activity technical stabilization audit was closed on 2026-12-19. Completed stabilization items are recorded in [the audit](docs/plans/POST_ACTIVITY_ARCHITECTURE_AUDIT.md).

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
- **Closure:** the Editorial foundation and the second registered theme, Aubade, are implemented. The next design milestone is family-by-family visual acceptance across both existing themes, starting with Relation; see [V4 Family Design Roadmap](docs/plans/V4_FAMILY_DESIGN_ROADMAP.md).

The detailed behavior-preservation requirements and design references are in [Visual Redesign](docs/plans/VISUAL_REDESIGN.md).

## Targeted QA — only when relevant

The Collection procedures are retained only for targeted maintenance of the frozen legacy component. Hint, Regex Input, Rich Content, Categorize, and Sequence procedures are regression references: repeat only the affected checks when their implementation changes or a concrete defect is reported. Deeper WebView/client-specific checks are targeted; the full client matrix is not a prerequisite for unrelated work.

## Deliberately deferred

- **Possible future capability — theme-only regeneration.** Explore whether a user could switch the selected theme and regenerate/update only `Styling` (the theme CSS bundle), without regenerating the Front and Back templates. This is an idea to evaluate, not a committed requirement or a change to the current generation contract.
- **Retired legacy component — Collection.** It is excluded from active work and from v4. Do not design a one-to-one replacement for it. A v3 legacy implementation may remain in the repository temporarily, but it does not constrain the breaking v4 model. Relation, not Collection, is the v4 model for Select and multi-source categorization.
- Audit and simplify the configuration surface after the visual composition is established. Look for redundant or derivable options (for example, whether `show_label` can be inferred from the presence of `label`). Preserve an option only when it supports a distinct, real use case; do not combine this cleanup with the current design-composition review.

- Extract duplicated Activity/Sequence DOM helpers only when a third concrete caller or a clear maintenance benefit appears.
- Split large modules only at demonstrated responsibility seams, not by line count.
- Keep Relation and Reorder as distinct task models; do not introduce a universal Activity Engine.
- Multiple Sequence lists, richer Sequence rows, localization, additional Activity types, and a Preview Engine remain product decisions for a later prioritization pass.

