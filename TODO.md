# Follow-up register

The post-Activity technical stabilization audit was closed on 2026-12-19. This file tracks the work that remains; completed stabilization items are recorded in [the audit](docs/plans/POST_ACTIVITY_ARCHITECTURE_AUDIT.md).

## Next phase — Visual Polish

- [x] Align Sequence row/handle proportions and unify selected/focus treatment (PRs #75 and #76).
- [ ] Review the shared Editorial design tokens across built-in components. Focus on consistent typography, colors, spacing, radii, controls, focus/selected states, responsive sizing, and Night Mode.
- [ ] Preserve the active-section indicator and the green Back result-focus marker during visual changes.
- [ ] Redesign repeatable-list controls as one coherent visual group: the `‹ / ›` step navigation and `Show more` currently feel detached from the list content and from each other. Revisit their placement, alignment, spacing, and visual hierarchy; make the expand/collapse control feel intentional rather than like a loose text link. Cover `show_label: false` and narrow mobile widths, while preserving the existing navigation/expand behavior and 44px touch targets.

Treat this as one coherent styling pass, not a component-by-component QA cycle. The token pilot is already implemented; this pass is the owner visual review and remaining polish, not a new architecture project.


## Future phase — Visual Redesign (planned, after Visual Polish)

A dedicated design pass is planned after the current token/consistency polish is closed. This is a broader rethink of the Editorial card design, not another round of isolated CSS fixes: revisit the overall visual language, card composition and hierarchy, component surfaces, typography scale, spacing/layout, and how controls belong to their content.

The repeatable-list controls from the owner's Vocabulary Starter screenshot are an explicit input: step navigation (`‹ / ›`) and `Show more` should become a coherent, well-integrated control pattern. Review all built-in components together, with desktop and narrow-phone layouts and both light and Night Mode in scope.

Preserve established component behavior, schema, User Action mappings, focus/selected semantics, and touch-target usability unless a separate product decision explicitly changes them. Do not start this redesign during the current Visual Polish pass.

## Targeted QA — only when relevant
Collection parsing/appearance, the Diagnostics overlay, and Hint behavior retain manual procedures in [Testing](docs/TESTING.md). Run the relevant procedure when changing that feature or investigating a reported defect. Deeper WebView/client-specific checks are likewise targeted; the full client matrix is not a prerequisite for unrelated visual polish.

## Deliberately deferred

- Extract duplicated Activity/Sequence DOM helpers only when a third concrete caller or a clear maintenance benefit appears.
- Split large modules only at demonstrated responsibility seams, not by line count.
- Keep Categorize and Sequence as distinct Activity implementations; do not introduce a generic Activity Engine.
- Multiple Sequence lists, richer Sequence rows, localization, additional Activity types, and a Preview Engine remain product decisions for a later prioritization pass.
