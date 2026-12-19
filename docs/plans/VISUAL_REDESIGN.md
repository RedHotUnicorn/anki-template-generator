# Editorial Visual Redesign

**Status:** Active planning phase, started 2026-12-19  
**Predecessor:** Visual Polish (completed 2026-12-19)

## Purpose

Rework the Editorial card as one coherent visual experience instead of continuing to patch individual CSS details. The goal is a clearer visual hierarchy, more intentional component composition, and controls that feel connected to the content they operate on.

This is a design phase, not a proposal to replace the component architecture or redesign Anki's review workflow.

## Design inputs

- The owner's Vocabulary Starter card and the previously shared screenshot.
- Repeatable-list controls are a concrete pain point: the `‹ / ›` step navigation and `Show more` currently read as detached controls. They should become one deliberate pattern, including when `show_label: false` and on narrow phones.
- Existing Front and Back content order, component variety, and the need for comfortable AnkiMobile use.

## Initial source-review observations

These are useful starting points for the design audit, not decisions about the final appearance:

- The card shell, component headings, metadata header, list items, Activity panels, and Sequence rows each establish their own visual grouping. The redesign should decide which layers deserve a surface and which should remain open.
- Several content components are visually open on Front but receive framed surfaces on Back. This may be intentional, but the rule should be made explicit and consistent.
- Definition, Example, Mnemonic, and Collection entries use different presentation patterns. Preserve meaningful differences while giving them a shared spacing and hierarchy logic.
- The repeatable runtime currently inserts step navigation into the component heading/title row when one exists (otherwise inside the list container), while the expand-mode `Show more` button is appended after the list. This is a DOM-placement difference, not just a styling mismatch; a small markup/runtime adjustment may be needed to make both modes share one deliberate control location. Preserve the existing actions and state behavior.
- The current responsive rules are deliberately small: card-shell padding, Activity option stacking, and Sequence result compaction. The redesign should consider narrow layouts as a first-class composition, not only a few breakpoint overrides.
- Night Mode already has semantic palette overrides for all current color tokens. Future visual changes should continue to use semantic tokens rather than creating component-specific light/dark palettes.

## Working design hypothesis

This is a proposal to evaluate during the audit, not a locked design decision:

- Keep the calm Editorial character, but make the card feel intentionally composed rather than like a stack of independently styled widgets.
- Establish three clear levels: card identity (metadata and Term), component sections (what each piece of content is), and the content/actions inside each section.
- Prefer open content sections as the default. Use a framed surface when it communicates containment or interaction; avoid adding an outer card around content that already consists of individually framed rows.
- Give component headings one predictable hierarchy and alignment. The current split between a small uppercase eyebrow on the left and a field title on the right should be reviewed as a design pattern, not merely adjusted by a few pixels.
- Treat repeatable controls as a consistent control rail associated with the list. Test a shared placement for step navigation and expand/collapse, with clear disabled/active states and 44px touch targets. On narrow screens the control group may reflow, but should not detach from its list.
- Preserve meaningful differences between definitions, examples, mnemonics, structured Collection rows, and interactive Activity panels instead of making every component look identical.

### Preferred first experiment

My current recommendation, to validate before committing to the full design:

1. Keep the existing calm Editorial character and card-shell geometry initially; redesign the hierarchy inside the card before changing the overall width or visual identity.
2. Make component headings more predictable: the content label should be the primary, left-aligned heading; the component role can become a quieter secondary cue instead of placing two competing labels on opposite sides.
3. Use open sections as the default. Reserve framed surfaces for meaningful groups such as interactive panels or structured rows, and avoid nested card-on-card treatments.
4. Put step navigation and expand/collapse in one shared control rail in the component heading. This keeps both modes in a predictable place before the content, stays reachable when a list item is long, and remains visible when `show_label: false`.
5. Preserve distinct semantics: definitions can remain scan-friendly, examples readable as prose, mnemonics highlighted, and Collection/Activity/Sequence retain clear task affordances.

The main risk in the heading-rail idea is crowding when field labels are long or the screen is narrow. Test it with long labels and long list items; the rail must stay distinct, retain 44px targets, and never squeeze the content into an unusably narrow column.

## Work sequence

### 1. Design audit and target concept

- Map the visual anatomy of a representative Front and Back card.
- Review component families together: Term/header, definition/example/mnemonic, Rich Content, Collection, Hint, Regex Input/Answer Reveal, Categorize, and Sequence.
- Identify repeated visual patterns, inconsistent hierarchy, unnecessary framing, spacing conflicts, and controls detached from their content.
- Produce a compact target design brief with the intended card shell, typography hierarchy, surface strategy, spacing rhythm, component treatments, and responsive behavior.
- Agree the direction before making broad CSS changes.

**Deliverable:** a concise visual specification and a small set of representative before/after targets.

### 2. Shared card composition

- Implement the agreed shell, section hierarchy, heading, typography, spacing, and surface rules.
- Keep component-specific treatments where they communicate real semantic differences.
- Use semantic tokens and preserve Night Mode parity.

### 3. Component and control patterns

- Apply the agreed patterns across built-in components as coherent families, not unrelated one-off patches.
- First implementation experiment: a shared control rail in the component heading for step navigation and expand/collapse. This keeps actions visible before long content and also works when labels are hidden; CSS and runtime markup may change, but action behavior does not.
- Redesign repeatable-list navigation and `Show more` as one integrated control group.
- Include title-visible and `show_label: false` variants.

### 4. Responsive and visual validation

- Review desktop and narrow-phone layouts.
- Review light mode and Night Mode.
- Use a small representative set: Vocabulary Starter, one Collection/list example, Categorize, and Sequence. Expand checks only when a specific change warrants it.

## Guardrails

Unless a separate product decision explicitly approves a change, preserve:

- Component behavior, schema, field parsing, and Front/Back ordering.
- User Action slot mappings and established focus/navigation semantics.
- Active-section indicator and green Back result-focus marker.
- Keyboard/touch interaction and minimum 44px control targets.
- Categorize and Sequence as distinct implementations; do not introduce a generic Activity Engine.

Prefer scoped, reviewable PRs. Do not combine a full CSS rewrite with behavior or architecture changes. Manual Anki testing should be finite and tied to the visual surfaces changed, not a repeat of the full technical QA matrix.

## Exit criteria

The phase is complete when the agreed design specification has been implemented across the built-in component families, repeatable controls feel integrated with their content, desktop/mobile and light/Night Mode have received a focused owner review, and all guardrails above remain intact.
