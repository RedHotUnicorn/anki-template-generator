# Follow-up register

The post-Activity technical stabilization audit was closed on 2026-12-19. This file tracks the work that remains; completed stabilization items are recorded in [the audit](docs/plans/POST_ACTIVITY_ARCHITECTURE_AUDIT.md).

## Next phase — Visual Polish

- [ ] Align the Sequence handle's highlighted/active area with the row height; review the selected and active treatment without changing drag behavior.
- [ ] Review the shared Editorial design tokens across built-in components. Focus on consistent typography, colors, spacing, radii, controls, focus/selected states, responsive sizing, and Night Mode.
- [ ] Preserve the active-section indicator and the green Back result-focus marker during visual changes.

Treat this as one coherent styling pass, not a component-by-component QA cycle. The token pilot is already implemented; this pass is the owner visual review and remaining polish, not a new architecture project.

## Targeted QA — only when relevant

Collection parsing/appearance, the Diagnostics overlay, and Hint behavior retain manual procedures in [Testing](docs/TESTING.md). Run the relevant procedure when changing that feature or investigating a reported defect. Deeper WebView/client-specific checks are likewise targeted; the full client matrix is not a prerequisite for unrelated visual polish.

## Deliberately deferred

- Extract duplicated Activity/Sequence DOM helpers only when a third concrete caller or a clear maintenance benefit appears.
- Split large modules only at demonstrated responsibility seams, not by line count.
- Keep Categorize and Sequence as distinct Activity implementations; do not introduce a generic Activity Engine.
- Multiple Sequence lists, richer Sequence rows, localization, additional Activity types, and a Preview Engine remain product decisions for a later prioritization pass.
