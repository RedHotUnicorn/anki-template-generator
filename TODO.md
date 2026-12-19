# Follow-up register

The post-Activity technical stabilization audit was closed on 2026-12-19. This file tracks the work that remains; completed stabilization items are recorded in [the audit](docs/plans/POST_ACTIVITY_ARCHITECTURE_AUDIT.md).

## Completed phase — Visual Polish

- [x] Align Sequence row/handle proportions and unify selected/focus treatment (PRs #75 and #76).
- [x] Align shared Editorial typography, control states, palette contrast, radii, and built-in component outer spacing (PRs #76, #80, and #83).
- [x] Preserve the active-section indicator and the green Back result-focus marker during visual changes.
- [x] Respect the system `prefers-reduced-motion` setting for nonessential Editorial transitions (PR #84).
- [x] Owner visual spot-check: Component Mode looks normal; Night Mode and narrow-screen layout work (owner confirmation, 2026-12-19).

The code review found all 55 semantic color tokens have Night Mode overrides, component styles contain no standalone palette literals, and responsive overrides are limited to the card shell, Activity, and Sequence. Visual Polish was closed after the owner's confirmation of Component Mode, Night Mode, and narrow-screen appearance. This was a focused visual review, not a claim that the full Anki client matrix has passed.


## Next phase — Visual Redesign

The Visual Redesign phase is now active. This is a broader rethink of the Editorial card design, not another round of isolated CSS fixes: revisit the overall visual language, card composition and hierarchy, component surfaces, typography scale, spacing/layout, and how controls belong to their content.

The repeatable-list controls from the owner's Vocabulary Starter screenshot are an explicit input: step navigation (`‹ / ›`) and `Show more` should become a coherent, well-integrated control pattern. Include `show_label: false`, placement/alignment on narrow phones, existing navigation and expand behavior, and 44px touch targets. Review all built-in components together, with desktop and narrow-phone layouts and both light and Night Mode in scope.

- [ ] First visual slice: place step navigation and expand/collapse in one shared component-heading control rail; retain 44px targets and support `show_label: false`.

Preserve established component behavior, schema, User Action mappings, focus/selected semantics, and touch-target usability unless a separate product decision explicitly changes them. Start with the design audit and target concept; agree on the visual direction before broad CSS implementation. The detailed phase brief is in [Visual Redesign](docs/plans/VISUAL_REDESIGN.md).

## Targeted QA — only when relevant
Collection parsing/appearance, the Diagnostics overlay, and Hint behavior retain manual procedures in [Testing](docs/TESTING.md). Run the relevant procedure when changing that feature or investigating a reported defect. Deeper WebView/client-specific checks are likewise targeted; the full client matrix is not a prerequisite for unrelated visual polish.

## Deliberately deferred

- Extract duplicated Activity/Sequence DOM helpers only when a third concrete caller or a clear maintenance benefit appears.
- Split large modules only at demonstrated responsibility seams, not by line count.
- Keep Categorize and Sequence as distinct Activity implementations; do not introduce a generic Activity Engine.
- Multiple Sequence lists, richer Sequence rows, localization, additional Activity types, and a Preview Engine remain product decisions for a later prioritization pass.
