# Editorial Visual Redesign

**Status:** Target direction documented; representative visual concepts pending owner review  
**Started:** 2026-12-19  
**Predecessor:** Visual Polish (completed 2026-12-19)  
**First implementation experiment:** PR #86 (merged 2026-12-19)

## Purpose

Redesign the Editorial card as one coherent study interface instead of continuing to patch individual CSS details.

The goal is a clear visual hierarchy, intentional composition, comfortable reading on phones, and controls that feel connected to the content they operate on. The design must serve both ordinary vocabulary cards and richer cards containing media, structured data, and interactive activities.

This is a visual-design phase. It is not a proposal to replace the component architecture, change Anki's review workflow, or redesign component behavior.

## Why this phase needs a target design first

The earlier plan correctly called for an audit and a target concept, but the first implementation experiment (PR #86, shared repeatable-list control rail) was completed before the whole-card target had been made explicit.

Treat PR #86 as a useful implementation experiment, not as proof that the final heading/control design is settled. Do not revert it simply because this specification is being expanded. Evaluate its proportions and placement as part of the complete card composition.

The order from this point is:

1. Map the current card and component families.
2. Agree on the target visual language and composition.
3. Establish shared design rules.
4. Implement those rules consistently across component families.
5. Validate only the representative Anki scenarios affected by each slice.

Broad CSS implementation must not get ahead of the target design again.

## Product and platform context

The generated output is an **Anki card template**, not a standalone mobile app screen. Anki owns the surrounding review interface, including the answer/review controls. The template owns the content rendered inside the card.

Design implications:

- Do not imitate an entire flashcard app or duplicate Anki's native review controls.
- Optimize the content for repeated study: a learner should quickly recognize the main prompt, read the answer, and find supporting material without navigating decorative UI.
- Anki renders HTML/CSS in embedded web views. A browser mockup is useful for exploration, but it does not replace checking the generated card in Anki Desktop and AnkiMobile.
- Preserve Anki template behavior such as the Back-side answer scroll target. The official manual documents the special `id=answer` behavior and platform-specific CSS classes.
- Avoid hover-only interactions: touch is a primary input.
- Prefer robust, broadly supported CSS and keep the existing generated-template/runtime architecture.

Useful platform references:
- [Anki Manual — Styling & HTML](https://github.com/ankitects/anki-manual/blob/main/src/templates/styling.md)
- [Anki Manual — Field Replacements and the answer scroll target](https://docs.ankiweb.net/templates/fields.html)
- [AnkiMobile — Preferences and card-template customization](https://docs.ankimobile.net/preferences.html)

## What the Vocabulary Starter screenshot tells us

The supplied screenshot is the first concrete whole-card reference. It shows a useful foundation and several problems to address:

- **Keep as a starting point:** the quiet metadata strip and prominent German Term establish a clear identity for the card.
- **Too many nested surfaces:** each repeatable component has a large outer white panel while its content is framed or tinted again inside it. The mnemonic similarly combines an outer panel with an inner dashed callout.
- **A control rail with too much visual weight:** the step counter/navigation occupies a tall, oversized pill and leaves a large blank heading area. The controls compete with the text instead of supporting it.
- **Hidden-label space is not truly hidden:** when the component label is absent, the empty heading/divider region still consumes noticeable vertical space.
- **Inconsistent control proportions:** step navigation and `Show more` are related list actions, but they currently look like different control families.
- **Spacing accumulates:** the gap after the Term, large outer padding, heading space, and inner content padding add up. On a phone, this makes the card feel longer than the amount of information requires.

The semantic distinctions are worth preserving: the definition can have a quiet explanatory emphasis, the example should read like prose, and the mnemonic should be recognizable as a memory aid. The redesign should simplify the **container hierarchy**, not flatten those content differences.

## Research and visual directions

The research points toward three relevant visual directions.

| Direction | Strengths | Risks for this project | Assessment |
|---|---|---|---|
| **Editorial / Reading Interface** | Strong reading hierarchy; works for definitions, examples, explanations, and long content; can remain visually quiet | Needs deliberate section hierarchy so the card does not become an undifferentiated text column | **Recommended foundation** |
| **Soft Card UI** | Makes independent groups and interactive areas easy to distinguish | Too many framed surfaces create vertical bulk and nested-card appearance | Use selectively |
| **Minimal Utility** | Compact, efficient, low visual noise | Can feel overly dry and make mnemonics, media, and semantic distinctions harder to recognize | Useful as a restraint, not the whole identity |

### Recommended direction: Editorial with selective soft surfaces

Keep the calm Editorial character already present in the theme, but make the card feel deliberately composed.

The recommended combination is:

- Editorial typography and open reading sections as the default.
- A restrained palette and a small number of semantic accents.
- Soft framed surfaces only when they communicate containment, interaction, selection, or a meaningful callout.
- Consistent heading, spacing, and control patterns across component families.
- Distinct component treatments where the content's meaning requires them.

Avoid turning the interface into a stack of white rounded rectangles. Also avoid the opposite extreme: making every component plain text with no distinction. The design should use the lightest visual treatment that still communicates the content structure.

### External visual references

These are inspiration and comparison material, not templates to copy:

- [Ankite](https://github.com/Swiddis/Ankite) — minimalist Anki template, editable color variables, mobile layout, and light/dark support. Useful as a reference for restraint and transparent styling.
- [Prettify](https://github.com/masulhasan/anki-template) — a more feature-rich responsive Anki template with theme customization. Useful for comparing how richer functionality can coexist with a coherent visual language.
- [Daily Deutsch](https://mydailydeutsch.de/) — language-learning vocabulary presentation where the target word remains prominent and supporting context is secondary.
- [Dribbble — Flashcard UI collection](https://dribbble.com/tags/flashcard) — visual exploration only. Some concepts use strong color, large isolated cards, and app-level navigation; those patterns should not be copied blindly into an Anki template.

### Relevant design-system guidance

The following sources provide reusable principles rather than Anki-specific solutions:

- [Queensland Government Design System — Card usage](https://www.design-system.health.qld.gov.au/components/card/tabs/overview) recommends using cards selectively; when people need to read information in order, lists and simple sections with headings can be clearer than separate cards.
- [Material Design — Cards](https://m2.material.io/design/components/cards.html) treats a card as a contained unit for a single topic and recommends fluid dimensions and responsive composition.
- [Apple Human Interface Guidelines — Layout](https://developer.apple.com/design/human-interface-guidelines/layout) emphasizes ordering content by importance, deliberate alignment, grouping related elements, progressive disclosure, and layouts that adapt to text and display-size changes.
- [MDN — Responsive web design](https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/CSS_layout/Responsive_Design) recommends fluid layouts, flexible images, and media queries where needed; a mobile-first single-column layout is a sound starting point.
- [GOV.UK Design System — Layout](https://design-system.service.gov.uk/styles/layout/) recommends starting with small screens and constraining long text lines; its general page guidance uses a maximum of 75 characters per line.
- [Material Design — Layout measurements](https://m2.material.io/guidelines/layout/units-measurements.html) gives 40–60 characters as a useful line-length range for text-heavy UI.
- [W3C WCAG 2.2 — Target Size](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum) defines a 24×24 CSS-pixel minimum criterion with exceptions; the enhanced 44×44 CSS-pixel target is a stronger benchmark.
- [Apple Human Interface Guidelines — Accessibility](https://developer.apple.com/design/human-interface-guidelines/accessibility) recommends 44×44 pt controls on iOS and highlights the importance of spacing between controls.
- [W3C WCAG — Contrast Minimum](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum) specifies a 4.5:1 contrast ratio for normal text and 3:1 for large text under the criterion.
- [MDN — prefers-reduced-motion](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/%40media/prefers-reduced-motion) describes respecting the user's reduced-motion preference.

The W3C CSS-pixel measurements and Apple's point measurements are different platform units; they are related usability references, not interchangeable unit conversions.

## Target visual specification

This is the agreed **direction** for the next design stage. Exact token values, type sizes, component dimensions, and final control placement are to be settled through representative mockups and owner review, not guessed in this document.

### 1. Whole-card composition

Front and Back should share the same visual grammar while keeping their different learning roles.

A typical card should read in this order:

1. **Metadata:** compact context such as language, part of speech, or level. Informative but visually quiet.
2. **Term / primary prompt:** the strongest typographic element and the first obvious point of attention.
3. **Content sections:** a clear, predictable sequence of definitions, examples, mnemonics, rich content, or activities.
4. **Local actions:** navigation, reveal, or selection controls placed with the content they affect.

The Back may contain more material than the Front, but it should not feel like an unrelated second interface. The answer and supporting content should be easy to scan in their intended order.

Do not spend card space reproducing Anki's outer application chrome or native review controls.

### 2. Component anatomy and headings

Built-in content components should follow one recognizable structural pattern:

- A component identity/heading area, when a label is useful.
- The component's content.
- A local control area, only when that component has actions.

Heading rules:

- The field/content label is the primary heading when present.
- The component role (Definition, Example, Mnemonic, etc.) is secondary metadata, not a competing title.
- Headings use a consistent alignment, type hierarchy, and spacing system.
- Long labels must wrap without colliding with controls.
- When `show_label: false`, do not leave a decorative empty heading or divider. Any necessary controls remain available, but the component should not reserve space for invisible text.
- A heading should not be forced onto every component if it adds no information.

### 3. Component surfaces and grouping

Use a simple surface hierarchy:

- **Open section — default:** plain content on the card canvas, separated by whitespace and clear typography.
- **Soft surface — selective:** a subtle background or border for a meaningful callout, a contained group, or a control area.
- **Structured row/panel — functional:** a stronger boundary for data rows, answer choices, editable inputs, and interactive results.

Rules:

- Do not wrap every component in a raised/outlined card.
- Avoid nested card-on-card treatments. If an outer component already has a surface, its ordinary content should not automatically receive another framed surface.
- Do not use borders and background fills where spacing and alignment already communicate the grouping.
- Use accent color to communicate meaning or state, not as decoration on every section.
- A surface should have a reason to exist: containment, interaction, semantic emphasis, or state.

### 4. Content-family treatments

Keep meaningful differences between component types while sharing the same design foundations.

| Component family | Intended treatment |
|---|---|
| **Term and metadata header** | The term is the visual anchor. Metadata is compact and secondary. Term sizing must remain responsive and avoid awkward overflow. |
| **Definition** | Clear, scan-friendly explanation. May use a restrained soft tint or edge accent, but should not require a separate large card. |
| **Example** | Readable prose with natural line length and comfortable line spacing. Keep it visually lighter than the term and avoid unnecessary framing. |
| **Mnemonic / callout** | A distinct but restrained highlight so it is recognizable as a memory aid, not confused with an ordinary definition. |
| **Rich Content** | Respect user-authored HTML and media. Provide safe sizing and overflow behavior without automatically decorating every inserted element with another card. |
| **Collection** | Use aligned structured rows/cells. The row itself communicates grouping; avoid adding an unnecessary outer card around already framed rows. |
| **Hint** | A clear, touch-friendly reveal control. Its visible state and revealed value should be easy to understand without a large panel. |
| **Regex Input / Answer Reveal** | Input should look and behave like a familiar form control. Correctness feedback should remain restrained and legible, including without relying on color alone. |
| **Categorize** | Interactive question, answer pool, selected answers, and results need clear functional grouping and reliable touch targets. |
| **Sequence** | Rows and drag handles need to communicate selection and reorder affordances while leaving the text area comfortable for scrolling. Results retain the established focus marker. |

### 5. Repeatable lists and local controls

Step navigation (`‹ / ›`) and expand/collapse (`Show more / Show less`) should form one coherent control pattern.

Target behavior and appearance:

- Controls are visually associated with the list they operate on.
- Their placement is predictable before the list content, so they remain reachable when an item is long.
- Step mode and expand mode share a consistent control language without being forced to display identical controls.
- The current position/count is secondary to the content.
- Controls must remain present when `show_label: false`, without creating a large empty header.
- On narrow screens, heading text and controls may wrap/stack; neither should be squeezed into an unusable column.
- Preserve disabled/active feedback, 44px minimum control targets, and existing keyboard, touch, and User Action behavior.

PR #86 introduced the first shared heading control rail. Treat the current styling and proportions as an experiment to evaluate against these target rules.

### 6. Typography and reading measure

Create a small, deliberate type scale instead of tuning each component independently.

- Term: distinct, prominent, responsive, and not excessively heavy.
- Component heading: clear but subordinate to the Term.
- Main content: comfortably readable, with a consistent body size and line height.
- Metadata and labels: smaller and quieter, but still legible on a phone.
- State labels and counters: compact, aligned, and preferably tabular where numeric.

Use relative sizing and fluid bounds where appropriate. As a starting point for text-heavy blocks, evaluate a line measure around 55–70 characters; headings, terms, tables, and interactive controls may use different widths. This range reconciles the 40–60-character Material reference with GOV.UK's general upper guidance of 75 characters; it is a design starting point, not a strict rule.

Avoid using uppercase, letter spacing, muted color, and small size all at once for secondary labels. Secondary text must remain readable.

### 7. Spacing and alignment

Establish a shared spacing rhythm for:

- Metadata to Term.
- Term to first content section.
- Heading to component content.
- Between components.
- Inside soft surfaces and interactive controls.
- Between repeated rows/items.

Use whitespace before adding borders. Align related content to a consistent content edge. Let long content grow naturally; do not constrain it to a fixed height or make users scroll inside nested component panels unless the interaction genuinely requires it.

### 8. Color, state, and accessibility

- Continue using the existing semantic theme tokens; do not introduce isolated component palettes.
- Preserve light/Night Mode parity for every new surface, border, text color, and state.
- Maintain readable text contrast. WCAG 2.2's 4.5:1 normal-text contrast is a useful baseline; large text has a 3:1 minimum under the cited criterion.
- Do not communicate correctness, selection, or focus using color alone. Pair color with structure, marker, icon, underline, or another clear visual cue.
- Preserve visible keyboard focus.
- Preserve reduced-motion support.
- Keep the existing 44px minimum interactive control target as a project usability requirement. It is a deliberate stronger target than WCAG 2.2's 24px minimum criterion.

### 9. Responsive behavior

Mobile is a first-class layout, not a desktop page compressed into a phone.

- Start with a readable single-column composition.
- Use fluid widths and responsive type; avoid fixed-width assumptions.
- Keep images and media inside the available content width.
- Let long field labels, German compound words, URLs, and rich HTML wrap or overflow safely.
- Keep touch controls reachable and sufficiently separated.
- On wider screens, use available space without creating excessively long reading lines.
- Test the narrowest realistic phone width with long labels and long content, not only short sample text.

The existing card-shell width/padding and typography scale must be reviewed as part of the overall composition. Do not assume the current maximum width is automatically correct.

### 10. Front and Back relationship

- Front and Back use the same component grammar and typographic scale.
- Their content order remains explicit and independent.
- Back should communicate the answer first, then supporting material in the configured order.
- Avoid arbitrary visual changes that make the same component family look unrelated on Front and Back.
- Preserve Anki's answer scroll behavior and the project's active-section/focus behavior.

## Visual audit scope

Before broad styling changes, map current behavior and appearance across these families:

| Family | Front review | Back review | Main questions |
|---|---|---|---|
| Term + metadata | Required | Required | Hierarchy, size, metadata density, spacing |
| Definition / Example / Mnemonic | Required | Required | Open vs framed treatment; shared heading and spacing rules |
| Rich Content | Required | Required | Images, audio, tables, raw HTML, overflow, nested markup |
| Collection | Required | Required | Row alignment, labels, structured data, outer framing |
| Hint | Required | Relevant paired view | Reveal affordance, spacing, touch target |
| Regex Input / Answer Reveal | Required | Required | Input appearance, feedback, answer relationship |
| Categorize | Required | Required | Question, pool, selections, controls, result states |
| Sequence | Required | Required | Rows, drag handle, focus, results and scroll behavior |

The audit should record:

- Which styles are shared and which are component-specific.
- Where the same semantic content receives inconsistent treatment.
- Where nested borders, backgrounds, or padding create unnecessary visual weight.
- Whether heading and control layouts survive long labels and narrow widths.
- Whether Front and Back use consistent component patterns.
- Which behaviors and indicators are functional requirements and must not be lost.

## Work sequence

### Phase 0 — Visual audit and target concept

The text specification and research review were completed in PR #88. The next deliverable is visual: create representative target layouts and obtain owner approval before changing shared CSS.

- Map one representative Front and Back for each component family.
- Capture the current appearance and identify repeated patterns and exceptions.
- Compare the three visual directions above against real project cards.
- Produce representative target layouts: Vocabulary Starter, Rich Content/media, Collection, Categorize, and Sequence.
- Agree the target before broad CSS changes.

**Deliverable:** this target brief, plus a small visual reference set and agreed representative layouts.

### Phase 1 — Design foundation

- Define a coherent type scale.
- Define spacing and content-width rules.
- Define surface levels and when each is allowed.
- Define heading and local-control patterns.
- Review semantic color roles and Night Mode parity.
- Keep values in shared tokens where possible.

**Deliverable:** a small design foundation expressed through semantic tokens and reusable component patterns.

### Phase 2 — Shared card composition

- Refine the overall card canvas, width, padding, metadata, Term, and section rhythm.
- Establish consistent Front/Back composition.
- Resolve heading and control placement, including the PR #86 heading-rail experiment.
- Avoid changing component behavior or schema.

**Deliverable:** consistent card shell and shared component anatomy.

### Phase 3 — Content components

Apply the shared foundations to Definition, Example, Mnemonic, Rich Content, Hint, and related content patterns. Keep their semantic differences.

**Deliverable:** a coherent ordinary-content experience.

### Phase 4 — Structured and interactive components

Apply the same visual language to Collection, Regex Input/Answer Reveal, Categorize, and Sequence. Keep task-specific structures and affordances.

**Deliverable:** interactive components that look related without being visually or behaviorally flattened into one generic component.

### Phase 5 — Responsive and visual validation

Use a finite representative set:

1. Vocabulary Starter with multiple repeatable fields, a long item, and `show_label: false`.
2. Rich Content with image/media and long text.
3. Collection with multiple structured rows.
4. Categorize and Sequence on Front and Back.

Review desktop and narrow-phone widths, Light and Night Mode. Expand testing only when a specific change warrants it.

**Deliverable:** owner-reviewed visual acceptance for the changed surfaces, with any remaining client-specific limitations recorded honestly.

## Guardrails

Unless a separate product decision explicitly approves a change, preserve:

- Component behavior, schema, field parsing, and Front/Back ordering.
- User Action slot mappings and established focus/navigation semantics.
- Active-section indicator and green Back result-focus marker.
- Keyboard/touch interaction and minimum 44px control targets.
- Existing repeatable-list navigation and expansion behavior.
- Anki's answer-scroll behavior.
- Categorize and Sequence as distinct implementations; do not introduce a generic Activity Engine.
- User-authored Rich Content without destructive rewriting.
- Night Mode and reduced-motion support.

Prefer small, reviewable PRs. Do not combine a full CSS rewrite with behavior or architecture changes. Automated checks protect generation and runtime behavior; the owner reviews rendered changes in Anki. Do not repeat the full technical QA matrix for unrelated visual slices.

## Exit criteria

The Visual Redesign phase is complete when:

- The target design has been agreed and documented.
- Shared typography, spacing, surface, heading, and responsive rules are implemented.
- Built-in component families follow those shared rules while retaining semantic distinctions.
- Repeatable-list controls feel integrated and remain usable with long content and hidden labels.
- Light/Night Mode and desktop/narrow-phone layouts have received focused owner review.
- Existing behavior, schema, User Actions, focus/selection semantics, and Anki scroll behavior remain intact.
- Remaining limitations are documented rather than treated as implicitly verified.
