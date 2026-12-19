# Follow-up register

The post-Activity technical stabilization audit was closed on 2026-12-19. This file tracks the work that remains; completed stabilization items are recorded in [the audit](docs/plans/POST_ACTIVITY_ARCHITECTURE_AUDIT.md).

## Next phase — Visual Polish

- [x] Align Sequence row/handle proportions and unify selected/focus treatment (PRs #75 and #76).
- [x] Align shared Editorial typography, control states, palette contrast, radii, and built-in component outer spacing (PRs #76, #80, and #83).
- [x] Preserve the active-section indicator and the green Back result-focus marker during visual changes.
- [x] Respect the system `prefers-reduced-motion` setting for nonessential Editorial transitions (PR #84).
- [ ] Owner visual spot-check of the current polish in light mode and Night Mode, at desktop and narrow-phone widths. Component Mode has been checked and looks normal (owner confirmation, 2026-12-19); remaining combinations are not yet recorded. Keep this finite; it is not a full client/feature QA cycle.

The code review found all 55 semantic color tokens have Night Mode overrides, component styles contain no standalone palette literals, and responsive overrides are limited to the card shell, Activity, and Sequence. The remaining review is the owner's visual spot-check, not another CSS architecture pass.


## Future phase — Visual Redesign (planned, after Visual Polish)

A dedicated design pass is planned after the current token/consistency polish is closed. This is a broader rethink of the Editorial card design, not another round of isolated CSS fixes: revisit the overall visual language, card composition and hierarchy, component surfaces, typography scale, spacing/layout, and how controls belong to their content.

The repeatable-list controls from the owner's Vocabulary Starter screenshot are an explicit input: step navigation (`‹ / ›`) and `Show more` should become a coherent, well-integrated control pattern. Include `show_label: false`, placement/alignment on narrow phones, existing navigation and expand behavior, and 44px touch targets. Review all built-in components together, with desktop and narrow-phone layouts and both light and Night Mode in scope.

Preserve established component behavior, schema, User Action mappings, focus/selected semantics, and touch-target usability unless a separate product decision explicitly changes them. Do not start this redesign during the current Visual Polish pass.

## Targeted QA — only when relevant
Collection parsing/appearance, the Diagnostics overlay, and Hint behavior retain manual procedures in [Testing](docs/TESTING.md). Run the relevant procedure when changing that feature or investigating a reported defect. Deeper WebView/client-specific checks are likewise targeted; the full client matrix is not a prerequisite for unrelated visual polish.

## Deliberately deferred

- Extract duplicated Activity/Sequence DOM helpers only when a third concrete caller or a clear maintenance benefit appears.
- Split large modules only at demonstrated responsibility seams, not by line count.
- Keep Categorize and Sequence as distinct Activity implementations; do not introduce a generic Activity Engine.
- Multiple Sequence lists, richer Sequence rows, localization, additional Activity types, and a Preview Engine remain product decisions for a later prioritization pass.
