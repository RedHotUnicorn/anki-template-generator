# Editorial Visual Redesign

**Status:** Concept A / Lexicographic Entry is accepted and in production; shared foundation is consolidated; Categorize and Sequence are visually harmonized; Collection's task-specific Editorial CSS is implemented, with targeted Anki review pending. In Phase 6, Hint's first Editorial CSS slice is merged in PR #128 and the owner manually confirmed its reveal behavior in Anki on 2026-12-22. Regex Input styling was introduced in PR #129; PR #130 corrected Back's question/answer order and prompt typography. The current follow-up removes the decorative active-section marker when a side has only one rendered component, without removing that component as a navigation target, and gives Regex Input / Answer Reveal an open rule-bounded Editorial treatment with restrained role captions. Targeted Anki review remains pending. Rich Content is the next supporting component to review. A possible future reconsideration of Collection is recorded in `TODO.md`; no deprecation is approved.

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

#### Vocabulary Starter whole-card concept — PR #92

The isolated Editorial Design Lab now includes a complete Front/Back composition proposal in `examples/design_lab/editorial_card/vocabulary-starter.css`. The stylesheet is appended only to the generated lab bundle and does not change the production theme.

The concept applies the agreed reading-first direction to one real vocabulary card:

- Compact metadata and a Literata Term establish the hierarchy.
- Meaning and Example are open reading sections rather than nested cards.
- The Mnemonic receives one selective soft surface; its inner dashed frame is removed.
- Hint and repeatable-list controls remain compact and touch-friendly.
- Rich Content stays open, and existing semantic tokens provide Night Mode colors.

This is a reviewable design hypothesis, not approval of final shared tokens or the production theme. The owner should review the whole Front and Back composition in Anki before its transferable rules are applied to the other component families.

### Back composition A/B — PR #94

The first whole-card Vocabulary Starter experiment established the Front direction, but owner review found that Back still felt unfinished. The next comparison therefore isolates Back composition while keeping Front, data, component behavior, and actions identical.

Two Card Types are generated from matching configurations and installed under one isolated Anki note type, so one note produces two cards with the same Front and different Backs:

- **A — Editorial Dictionary:** open, typography-led article. Meaning and In context remain unboxed reading sections; one selective Memory cue surface; Media & audio stays open.
- **B — Study Sheet:** Meaning and In context share one continuous, softly framed primary-answer surface. Supplementary memory/media remain outside that group.

The local-control rule is explicit in both variants: step navigation (`‹ / ›`) and expand/collapse (`Show more`) occupy the same right-aligned row as the section label. They use muted secondary styling, while preserving the 44px minimum touch target. Do not create a separate blank control row to accommodate them.

The old Back active-section indicator disappeared because the experimental component rules reset `box-shadow` after the theme's marker rule. The runtime still assigns `data-atg-active-section`; the visual layer must preserve its marker after surface styling. PR #93 corrects the old lab stylesheet, and the two new concepts restate the marker rule after their component surface rules. This is a CSS cascade defect, not a reason to remap or change User Actions.

**Review gate:** compare A and B on the same note at desktop/narrow-phone widths and in Light/Night Mode. Confirm the heading/control row, the Back active-section marker, list stepping/expansion, and the meaning/example reading flow. Do not promote either experimental stylesheet into the production theme until the owner selects a direction.

### Research reset — 2026-12-19

The first whole-card Vocabulary Starter experiment and the Back A/B follow-up changed the surface styling but retained nearly the same component order and visual hierarchy. The owner found the result cleaner but still unfinished and amateurish. Those experiments are not an approved design foundation.

The research index and updated task definition are now recorded in:

- [Vocabulary Card Design Research](../research/VOCABULARY_CARD_DESIGN_RESEARCH.md) — checked visual/product references, research sources, inspection-status notes, evidence limits and hypotheses.
- [Vocabulary Card Redesign Brief](VOCABULARY_CARD_REDESIGN_BRIEF.md) — product question, constraints, three materially different information-architecture directions, concept deliverables and acceptance criteria.

The next design exploration must produce three complete visual Front/Back concepts before any new CSS/Anki installation test:

1. **Lexicographic Entry** — answer/meaning-first learner-dictionary composition.
2. **Context in Use** — example-led composition with the target word made conspicuous in a natural sentence.
3. **Lexical Study Record** — structured lexical reference layout with a compact identity block and clearly differentiated supporting facts.

All three must use the same test data, preserve the current independent Definition and Example lists without implying a nonexistent 1:1 pairing, and keep the Front/review interactions comparable. The output of this phase is visual artefacts for owner review, not production stylesheets.

The owner should be able to compare them without changing Anki or running a new installation workflow. Only after a direction is selected should it be mapped to the component system and tested in one contained Anki note type beside the existing test type.

#### Configuration principle from owner review

The owner prefers Concept A — Lexicographic Entry — but explicitly rejects a vocabulary-specific hardcoded renderer. Metadata such as part of speech, grammatical gender, and CEFR level must occupy a generic, configurable metadata region.

The project already has the beginnings of the intended separation:

- Anki fields contain note-specific values.
- `template.json` maps those fields into the generic Header and ordered Front/Back components.
- The Editorial theme owns type, spacing, grouping, and responsive presentation.
- Optional `CardConfig` provides limited note-specific overrides; it is not a second template/layout language.

Do not expose every CSS decision as JSON. Keep the mapping and structural decisions configurable, and visual details as theme defaults. A generic grouping/region primitive may be considered only if the selected design proves the current Header + component arrays insufficient. No dictionary-specific renderer or speculative nested layout DSL.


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


## Community research synthesis — 2026-12-19

This section records the second research pass prompted by the first static concept review. The purpose is to preserve the reasoning and the source trail, not to turn community preferences into universal rules.

### What the community discussions actually agree on

The strongest recurring themes across Anki Forums and Reddit are:

1. **Readable body text beats decorative alignment.** Long explanations and examples are easier to scan when line starts are predictable, line length is constrained, and line-height is comfortable. Left/start alignment is a strong default for prose, but short prompts and isolated terms can still benefit from deliberate centering or a distinct composition.
2. **There is no universal alignment consensus for every card.** Some users prefer centered short-answer cards because the focal point remains visually stable; others prefer start alignment for consistency. The right rule is content-sensitive: prose should be optimized for reading; a single short prompt can be treated as a display element.
3. **Keep the styling layer understandable.** Anki's own simplicity is intentional: complex graphical treatments can introduce platform-specific bugs and make templates harder to customize. Our system can be more capable, but the CSS should remain tokenized, scoped, and explainable.
4. **Cross-platform behavior is part of the design, not a final cleanup.** Audio controls, mobile WebViews, CSS resets, images, and platform-specific rendering need actual client checks. Avoid replacing native Anki controls with decorative lookalikes unless there is a concrete functional reason.
5. **Do not mistake visual polish for learning design.** A beautiful template cannot compensate for overloading a card. The main prompt/answer should remain dominant; supporting context should be discoverable without competing with the retrieval task.

### Ankite: what to borrow, what not to copy

[Ankite](https://github.com/Swiddis/Ankite) remains the strongest visual reference for restraint and hackability. Its project description explicitly calls out editable color variables, consistent light/dark behavior, and mobile support. Its typography also demonstrates that emphasis need not mean bold: the word can be made prominent through scale, typeface, spacing, and weight.

Borrow:
- a small, transparent set of color variables;
- restrained light/dark palettes;
- typography-led hierarchy rather than a pile of decorative containers;
- a readable serif as a possible display treatment for the target term;
- a design that remains easy to inspect and modify.

Do not copy:
- its exact centering and card composition;
- assumptions that every note is a simple vocabulary card;
- any app-level decoration that duplicates Anki's own reviewer UI;
- bundled fonts or backgrounds without checking licensing, package size, and platform fallback behavior.

The serif direction is an experiment, not a decision. Compare it with a refined system sans on the actual German compound word and on mobile. Do not select a font solely because it looks attractive in a desktop screenshot.

### Practical synthesis for this project

- **Term:** use typography as composition. Compare an Ankite-inspired serif at regular weight with a refined system sans at regular/medium weight. Avoid bold as the only hierarchy mechanism. Test long compounds, diacritics, and narrow widths.
- **Metadata:** compact, secondary, and aligned consistently; it must not compete with Term.
- **Definition:** open, readable prose; optional subtle semantic cue, not a mandatory large panel.
- **Example:** prose-first, start-aligned, with enough line-height and natural wrapping. Inline emphasis and audio should remain attached to the example they belong to.
- **Mnemonic:** a distinct but quiet memory-aid treatment; a soft surface is justified if it helps recognition.
- **Hint:** an unmistakable reveal affordance, not a generic decorative circle. Preserve placeholder, reveal progression, and touch target.
- **Audio:** retain the actual Anki replay control for native `[sound:...]` markers. HTML `<audio>` is a separate case and should be tested separately. Do not render a fake play circle in a mockup.
- **Repeatable lists:** navigation and expansion controls must remain connected to their list, stay reachable with long content, and work when labels are hidden.
- **Active section:** the existing active-section marker is functional orientation feedback for section navigation. It is a hard design requirement, not decoration. Preserve its relationship to the section focus and scrolling.
- **Activities and structured data:** use stronger surfaces where selection, focus, editable input, or result states require them. Do not flatten these into plain prose.

### Source trail: Anki community and implementation references

These sources were reviewed for this synthesis. Forum/Reddit threads represent community discussion and individual preferences, not formal usability studies.

- [Ankite — GitHub repository](https://github.com/Swiddis/Ankite) — minimalist, hackable template; color variables, light/dark behavior, mobile support, and bundled Literata font.
- [Modernize default card template for readability and simplicity — Anki Forums](https://forums.ankiweb.net/t/modernize-default-card-template-for-readability-and-simplicity/53356) — discussion of line length, line-height, alignment, typography, and vertical spacing.
- [Modernize default card templates — revised proposal and technical details](https://forums.ankiweb.net/t/modernize-default-card-templates-for-readability-revised-proposal-and-technical-details/54669) — practical CSS proposal and discussion of responsive line length, logical alignment, and system fonts.
- [Should Anki modernize the default card template for readability? — r/Anki](https://www.reddit.com/r/Anki/comments/1hhb4tz/) — Reddit reaction to the readability proposal; useful for contrasting preferences, not for claiming consensus.
- [Why is text aligned to center by default? — Anki Forums](https://forums.ankiweb.net/t/why-is-text-aligned-to-center-by-default/69915) — explicit disagreement about centered versus start-aligned cards; reinforces content-sensitive alignment.
- [Cross-platform Card design — Anki Forums](https://forums.ankiweb.net/t/resources-cross-platform-card-design/69419) — platform differences, audio/TTS, CSS resets, and examples for AnkiWeb/AnkiMobile.
- [Make Prettify templates the default templates — Anki Forums](https://forums.ankiweb.net/t/make-prettify-templates-the-default-templates/41147) — community reaction to richer templates, including warnings about cross-platform graphical inconsistencies.
- [Prettify — GitHub](https://github.com/pranavdeshai/anki-prettify) — richer customizable template reference; use for comparison, not wholesale adoption.
- [Better Designed Card Templates — Anki Forums](https://forums.ankiweb.net/t/better-designed-card-templates/53270) — example of restrained templates designed around readability and platform consistency.
- [Minimalist / Clean Design for Anki Decks — r/Anki](https://www.reddit.com/r/Anki/comments/1qtplyc/) — a recent minimalist CSS example and light/dark discussion; a small sample, not a broad consensus.

### Design decision after this research

The recommended direction remains **Editorial / Reading Interface with selective soft surfaces**. The research does not justify a universal centered or left-aligned layout, nor a universal serif or sans choice. The test lab therefore compares Term typography while keeping body text readable and start-aligned, and exercises the real interaction states that the first static concept omitted.



### Content-length-aware composition (proposed rule)

A single alignment and type treatment should not be imposed on content of every length. The composition should respond to the amount and shape of the content, rather than treating centered versus start-aligned text as a universal choice.

Initial design hypothesis:

- **Very short content** (for example, one to three short words): allow a larger display size and centered composition when the component's role supports it.
- **Short phrases:** use an intermediate scale; centering may remain appropriate if the block still reads as a single focal phrase.
- **Multi-line prose:** switch to normal reading typography and start alignment.
- **Long content:** prioritize a comfortable reading measure, line-height, and natural wrapping; avoid oversized display treatment.

This must not be implemented as a simplistic word-count threshold. Word count alone is a poor proxy: a few long German compounds can occupy more space than several short words. The decision should consider rendered text length/shape and available content width, with responsive behavior on narrow screens.

The rule is **semantic and component-aware**:
- Term can use a display composition for short values and scale down or reflow for long terms.
- Definition and Example should remain prose-oriented; they should not become oversized and centered merely because a short sample happens to contain few words.
- Other component families should opt into adaptive composition only where it improves comprehension.

Treat `auto` as a composition mode, not merely an automatic font size. It may adjust type scale, alignment, content measure, and spacing together. Explicit `compact` and `reading` modes may remain available where authors need predictable control. Any transitions between modes should be restrained and stable, not visually jumpy.

**Prototype requirement:** compare short, medium, and long content using the same component and across desktop/narrow-phone widths. Include short words, long German compounds, and multi-line prose. Validate that the chosen rule improves hierarchy without causing abrupt layout changes or inconsistent component behavior.

This is a design hypothesis for the visual test lab, not a finalized schema/API contract.

### Composition and prominence principles (owner discussion, 2026-12-20)

- Keep ordered flat Front/Back component arrays as the default. Their limitation is that order alone cannot encode semantic grouping or parent/child relationships, but this is not sufficient reason to introduce nested layout configuration. First use Header, existing component options, and theme-level grouping; add a generic structural primitive only for a proven reusable case.
- Treat visual prominence as independent from order. Explore four semantic levels — `prominent`, `normal`, `subtle`, `quiet` — as design vocabulary, not fixed CSS values or approved schema fields.
- Derive default prominence from semantic/component role and let the theme translate it into accessible typography, contrast, spacing and surfaces. Consider an optional template-level override only if a real use case cannot be served by defaults. Do not put routine prominence settings in per-note `CardConfig`.
- Avoid numeric 1–10 scales and avoid assuming that later content is always less important. Validate with metadata, primary answers, long examples, and note-specific essential mnemonics.

See the updated [Vocabulary Card Redesign brief](VOCABULARY_CARD_REDESIGN_BRIEF.md), sections 2B and 2C.


### Refined Concept A composition — 2026-12-20

The first concrete, data-driven composition proposal is recorded in [Concept A — configurable composition specification](../design/CONCEPT_A_COMPOSITION_SPEC.md). It maps generic metadata fields into the existing Header, maps the Front and Back to the existing flat component arrays, and explores role-derived prominence without adding schema or CardConfig options.

The initial assessment is that current composition mechanisms appear sufficient for information order and metadata placement. The remaining proof points are Header empty-state behavior and whether adjacent Definition/Example components can form a coherent lexical core through theme-level styling alone. This is a design proposal for owner review, not approval to change production CSS, schema, or runtime.


## Cross-family applicability audit — 2026-12-20

The vocabulary-card research was reviewed against the other built-in component families. The result is a shared visual foundation, not a universal card composition. The audit is a design assessment based on the current architecture and documented component families; it is not a claim that every family has completed visual validation.

### Shared principles

These principles should remain consistent across the Editorial theme:

- **Hierarchy:** make the task, primary content, supporting content, and available actions distinguishable without relying on decoration alone.
- **Readable content:** use content-appropriate type, line length, line height, and wrapping. Prose, short prompts, tabular values, and draggable labels do not need identical alignment or sizing.
- **Consistent rhythm:** reuse spacing and sizing tokens while allowing denser layouts where the content structure requires them.
- **Semantic states:** use the existing semantic palette for focus, selection, success, warning, and other meaningful states; maintain Light/Night Mode parity.
- **Selective surfaces:** use framing when it communicates containment, interaction, selection, or a callout. Do not frame every component by default.
- **Responsive and accessible interaction:** preserve touch-sized controls, visible focus/active states, keyboard/touch support, reduced-motion behavior, and robust narrow-screen wrapping.
- **Feedback:** make state changes understandable and local to the content or action that caused them.

These are shared design principles, not requirements to use one alignment, font, surface, or layout everywhere.

### Family-specific application

| Family | Shared principles to apply | Family-specific design concern |
|---|---|---|
| Informational content (Term, Definition, Example, Mnemonic, Rich Content, Hint) | Reading hierarchy, content-aware typography, restrained surfaces, readable prose | Distinguish prompt, answer, evidence, memory aid, media, and progressive hint without imposing one fixed composition |
| Collections and structured choices | Hierarchy, spacing, semantic states, responsive wrapping | Preserve row/column relationships, scanability, and the relationship between values and controls |
| Input / answer checking | Typography, accessible focus, semantic feedback | Make input, submitted/revealed answer, and correctness state legible without noisy status decoration |
| Categorize | Semantic states, control consistency, accessible interaction | Make categories, available items, selection, placement, and result states immediately distinguishable |
| Sequence | Semantic states, control consistency, accessible interaction | Make order, active/dragged item, move affordance, and final sequence clear while preserving scroll usability |

Categorize and Sequence should share visual tokens and interaction-state conventions, but remain distinct implementations. A common appearance does not justify a shared behavior engine.

### What should not become universal

Do not impose Concept A's metadata → Term → Definition → Examples reading order on other families. Do not mandate left alignment, a serif display face, open unframed sections, or a particular prominence level for every component. These are context-sensitive design choices. The four prominence labels (prominent, normal, subtle, quiet) remain design vocabulary for exploration, not schema fields or a required per-component configuration API.

### Existing foundation and gaps

The project already has semantic color tokens with Night Mode overrides, shared spacing/typography and control styling, responsive rules, reduced-motion support, and distinct Activity implementations. This is a useful base. The remaining work is primarily to apply and review the visual language consistently across representative content families, not to introduce a new design-system runtime or layout abstraction.

The next prototype should therefore validate the information-card direction using existing components and composition mechanisms. Later family passes should reuse the shared visual foundation while designing each interaction around its own task.

### Audit conclusion

**Keep one visual language, not one universal layout.** No new architecture, generic Activity Engine, nested component grouping, or broad configuration surface is justified by this audit. Record a concrete failing use case before proposing any such extension.


### Design-system boundary and theme portability — owner direction, 2026-12-20

The agreed direction is one shared visual contract with theme-specific implementations and task-specific compositions. **Editorial Design System** names the visual foundation being developed for the Editorial theme; it must not become a synonym for one universal card layout or a hard-coded collection of Editorial CSS declarations.

Keep three concerns distinct:

1. **Theme-agnostic visual contract:** semantic roles and expectations that can be understood independently of a particular visual style. Examples include primary/body/secondary text roles, semantic status roles, focus/selected/disabled states, spacing roles, readable content behavior, responsive constraints, and minimum interactive target requirements.
2. **Theme implementation:** CSS tokens and component patterns that map that contract to a particular appearance. Editorial may choose its restrained palette, reading-oriented typography, open sections, selective soft surfaces, and editorial spacing. A future theme can map the same semantic roles to different colors, typefaces, radii, surfaces, and density.
3. **Task-specific composition:** the arrangement and hierarchy of content for a particular card family. Lexicographic Entry, Collection, Categorize, and Sequence may share the contract and theme tokens without sharing one layout.

The current implementation should remain CSS-first and use the existing scoped theme assets and generation pipeline. Do not introduce a new design-system runtime, theme plugin API, or abstraction layer solely to prepare for hypothetical future themes.

For portability:
- Prefer semantic token names that describe purpose, not Editorial appearance (for example, `--atg-text-primary` rather than `--atg-ink-editorial`).
- Keep font families, exact type scale, colors, radii, surface treatments, and composition-specific spacing as theme-owned values.
- Keep shared component selectors and state conventions independent of a particular palette or font wherever the existing architecture permits.
- A future theme should be able to implement the same semantic contract with its own token values and visual patterns, without inheriting Editorial's serif choices, horizontal-rule treatment, or open-reading composition.
- Do not promise that arbitrary themes can be swapped without CSS work: portability means reusing the semantic contract and component/state expectations, not sharing one finished stylesheet unchanged.

The existing semantic tokens are a useful starting point, not proof that the current CSS is already fully theme-independent. Establish the boundary incrementally during the Visual Redesign; avoid a broad CSS rewrite.


### Concept A section rhythm and active state — owner direction, 2026-12-20

The first Anki implementation prototype has been reviewed by the owner. The next isolated refinement follows these rules:

- Every Back information section begins with a thin horizontal divider.
- Directly below the divider, the left side contains the component-role label and the optional field title. The right side is reserved for local controls only (step navigation or `Show more`).
- When a component has no local controls, its field title remains on the left; it must not be pushed to the far right to fill an empty action area.
- On narrow screens, left-side labels may wrap, but the control column remains on the right and keeps its touch targets.
- The active Back information section is indicated by a very subtle full-section tint bounded by horizontal rules. Replace the vertical left rail for this Concept A reading interface; do not remove the underlying active-section behavior.
- Use one consistent vertical rhythm. Avoid stacking outer section margins with heading margins, list margins, and Rich Content element margins.
- Use existing semantic palette tokens so the active state has Light/Night Mode parity. Do not add a new token or configuration option for this prototype.

These rules refine the **informational reading sections in Concept A**. They are not a universal layout mandate for Collection, Categorize, Sequence, or other component families; those retain task-appropriate compositions and state affordances.


### Concept A heading alignment and compact rhythm — owner review, 2026-12-20

The next Anki screenshot exposed that the 44px action target made the repeatable controls appear visually lower than the labels, despite sharing a heading container. The follow-up prototype pins both heading content and action controls to the same explicit grid row and vertically centers them without reducing the 44px target.

Additional refinements:
- Keep the right column exclusively for actions; never move a field label there when a section has no control.
- Preserve left alignment for Rich Content role and field labels.
- Reduce the active-section overlay to a very light tint, retaining its top and bottom horizontal boundaries and Night Mode pairing.
- Remove excess section/list/paragraph spacing without changing readable line-height or native Anki audio behavior.

This remains an isolated Concept A style experiment. It does not change shared Editorial CSS, schema, renderers, runtime, or User Actions.


### Concept A Rich Content heading correction — owner screenshot, 2026-12-20

The latest Anki screenshot confirmed that the `Additional material` field title still aligned to the far right. This is a markup difference, not a missing or stale CSS file:

- Repeatable Definition / Example / Mnemonic headings render a nested `anki-component__heading-copy` plus an action-controls host.
- Rich Content renders the `CONTENT` eyebrow and field title as direct siblings inside `anki-component__heading`, with no action host.
- The base heading rule uses `justify-content: space-between`; the Concept A overlay must explicitly switch the Rich Content heading to a compact, left-aligned flex row.
- Rich Content must not reserve the 44px row needed by repeatable actions.
- Reduce section padding and heading-to-content gaps slightly while preserving repeatable controls' 44px minimum targets.
- Further soften the active-section overlay, with separate Light/Night values.

No markup, renderer, runtime, schema, shared Editorial CSS, or User Action changes are required.


### Concept A first-section spacing correction — owner screenshot, 2026-12-20

The latest screenshot and source CSS review exposed one remaining cascade issue:

- The shared Editorial `components.css` adds `margin-top: 0.65rem` to the first Back component immediately following Term using a high-specificity adjacent-sibling selector.
- The existing Concept A component reset had lower specificity, so Definition retained this extra top margin even though the overlay set the component's margin to zero.
- The Design Lab overlay now resets the same adjacent-sibling relationship at matching specificity, then keeps the standard divider/padding rhythm for Definition.
- Section top/bottom padding and heading bottom margin are reduced slightly and consistently. Repeatable controls keep their existing 44px minimum targets and remain in the same heading row.
- No changes are made to HTML structure, renderers, runtime, shared Editorial theme, or User Action mappings.

The remaining visual review should compare the distance from the Term divider to Definition with the equivalent spacing before subsequent sections.


### Concept A compact repeatable controls — confirmed layout cause, 2026-12-20

Review of the generated HTML, bundled CSS, and runtime from the owner's ZIP confirmed:

- Runtime inserts step navigation into the existing `.anki-field-list__controls` host inside each repeatable `.anki-component__heading`; the HTML structure is correct.
- The Concept A overlay forced `grid-template-rows: minmax(44px, auto)`. This made every visible heading row at least 44px tall, even though its labels are much shorter.
- The step buttons also had a 44px box height. The visual row and the interaction target were therefore the same dimension, leaving no way to tune editorial rhythm separately.

The next isolated CSS experiment separates these two concerns:
- Use a 32px visual row for repeatable navigation and expansion.
- Keep a 44px vertical touch area by extending each transparent button pseudo-element 6px above and below the visible button.
- Use the section's 6px top padding and the heading's 6px bottom gap to contain that extension, so it does not overlap the text content or neighboring section divider.
- Keep the label-hidden case at a full 44px row because it has no visible heading text to align against.

No HTML, renderer, runtime, shared theme, schema, or User Action changes are proposed.


### Concept A Desktop control margin and aligned field-title columns — owner measurements, 2026-12-20

The owner's live Anki Desktop computed-style report established the exact cross-platform cause:

- `reviewer.css` applies the global `button { margin: 1em 0.5em; }`.
- At the step button's computed font size of 20.25px this becomes 20.25px top/bottom and 10.125px left/right.
- The Concept A step button had an explicit 32px height but no margin reset. The two vertical margins expanded the Grid controls item and heading row to 72.5px.
- The Hint `Show more` control already had `margin: 0` in the packaged repeatable styles, which is why it did not show the same expansion.
- AnkiMobile and regular desktop browsers did not reproduce the same margin cascade; the correction therefore needs to be narrowly scoped to the Concept A step buttons, not a global layout reduction.

The next style iteration:
- Explicitly sets `margin: 0` on Concept A step buttons, retaining the 32px visual control and 44px vertical hit area.
- Restores generous but measured section padding and heading-to-content spacing rather than compacting the page to compensate for the accidental margins.
- Aligns section headings with three visual columns: role label at the left, field title at a common middle start position, and controls at the right.
- Gives Rich Content the same reserved right-hand column so `Additional material` aligns with the other field titles.
- Keeps the layout content-aware on narrow screens, preserving wrapping and touch sizes.

No shared Editorial theme, renderer, runtime, schema, HTML, or User Action changes are proposed.


### Concept A section-title alignment and restored editorial spacing — owner direction, 2026-12-20

The owner clarified that the section heading hierarchy should have a stable horizontal rhythm:

- Role label remains at the left edge.
- Every field title starts at one shared vertical line near the middle of the card.
- List controls remain at the far right.
- Rich Content reserves the same empty action column as repeatable lists so `Additional material` aligns with the other field titles.
- The Back should retain generous editorial breathing room; the accidental Desktop button margins must be removed rather than compensating by compressing section padding or content gaps.

The Design Lab prototype uses two equal text columns within the left heading area and a right action column with a consistent minimum width. Rich Content uses the matching three-column grid. Section padding and heading-to-content spacing are restored to deliberate, readable values.

This is specific to the Concept A information-card composition and does not impose a universal heading layout on other component families.


Alignment guard: keep the repeatable heading's right grid track at `minmax(8rem, max-content)`, not plain `max-content`. The runtime hides an empty controls host with `:empty { display: none; }`; a non-zero grid-track minimum is therefore required to keep field-title alignment stable when a repeatable list has no visible controls.

### Concept A post-#107 owner review — 2026-12-20

The owner reports that the Anki Desktop step-button sizing is now acceptable. The next isolated refinement addresses four remaining visual/interaction observations:

- Add a small amount of vertical breathing room between Back information sections; do not reduce the 44px action targets or change prose line-height.
- Make the active section easier to identify while keeping the Concept A treatment as a full-width tint with horizontal boundaries, not a vertical rail. Reuse existing selected/active semantic tokens and retain Night Mode parity.
- Keep the final visible component selected when the card reaches its bottom. The viewport-center heuristic cannot always center the last section at the scroll limit; the interaction runtime must recognize the card-bottom boundary.
- Suppress the generic vertical active rail on the Back Term. It is an identity anchor in Concept A, not one of the open information sections.

Heading semantics need one explicit distinction before changing markup: the current repeatable renderer puts the component role (for example, `DEFINITION`) in the eyebrow, and the configured `label` (for example, `Meaning`) in the title. The underlying Anki field name (for example, `Definitions`) is hidden whenever a custom label is supplied. Do not swap these until the owner confirms whether the desired middle title is the configured display label or the literal Anki field name.



### Concept A label-first section headings — owner direction, 2026-12-20

This decision supersedes the earlier Concept A three-column heading guidance above (role at left, field title in the middle, controls at right):

- The configured `label` is the primary visible heading and starts at the left content edge.
- Do not display the component role (DEFINITION, EXAMPLE, HINT, CONTENT) as a second visual label. Keep component identity in classes/data attributes for implementation, runtime, and diagnostics.
- The underlying Anki field name may be shown as an optional, quiet secondary annotation through `show_field_name: true`; it is off by default.
- An explicitly empty `label` must not produce an empty heading or fall back to a humanized Anki field name. When `label` is omitted entirely, preserve the existing humanized field-name fallback; do not repeat it as a secondary field-name annotation. If the label is explicitly empty and `show_field_name` is enabled, the raw field name may appear by itself.
- Controls remain in their own right-hand column. Rich Content has no action column and its label stays at the left edge.
- This is specific to Concept A's informational sections (Definition, Example, Mnemonic, Rich Content). Collection and interactive families retain their task-appropriate compositions.

The renderer keeps role metadata available, while the Concept A overlay controls its visual presentation. No new layout abstraction or schema version is introduced; `show_field_name` is one optional boolean component setting.


## Delivery roadmap — working Anki cards as the outcome

The outcome of this phase is a set of **generated, usable Anki card types**. Design research and the shared visual foundation are means to that outcome, not deliverables that can substitute for working cards.

Work proceeds in production-sized slices. Each family must pass its own acceptance criteria before the next family is treated as delivered. A static mockup or Design Lab overlay is evidence for visual direction, not production completion.

### Phase 0 — Close Concept A composition proof points

Resolve the remaining questions already listed in the follow-up register:

- Verify metadata empty states and missing-field behavior.
- Verify role-derived prominence without introducing a per-component prominence option.
- Test whether adjacent Definition and Example components can form a coherent lexical core through theme-level styling and the current flat component arrays.
- Stress-test alternative metadata, missing metadata, short and long Terms, independent Definition/Example lists, optional Rich Content, and narrow screens.
- Add a generic structural extension only if a concrete failing use case demonstrates that existing composition mechanisms cannot express the requirement.
- Finish with one contained Anki review of the representative data/content cases.

**Exit condition:** the Concept A composition is understood well enough to implement without relying on hardcoded sample data or an unproven layout extension.



### Initial Editorial theme direction — owner decision, 2026-12-21

The accepted Concept A / Lexicographic Entry visual language becomes the starting implementation of the project's initial **Editorial** theme. It is not a disposable Design Lab overlay and must be included automatically in generated theme CSS.

Keep two levels distinct:

- The shared Editorial language covers the card shell and reading measure, typography roles, metadata treatment, palette and surfaces, spacing rhythm, controls, focus/active states, responsive behavior, and Light/Night Mode.
- The Lexicographic Entry composition uses the language for its vocabulary content: Term, Hint, Definition, Example, Mnemonic, and Rich Content. Its section-heading and repeatable-control layout rules must remain limited to those lexical components.

Collection, Categorize, and Sequence reuse the shared visual language where appropriate but retain their own task-specific compositions. In particular, do not apply the Lexicographic Entry heading grid to Collection, whose renderer shares generic heading markup.

Implementation stays in the existing package CSS pipeline: theme assets use the generated card-scope placeholder, and the generator includes them automatically. No manual CSS append, per-template style switch, new theme ID, or new schema option is required for this first composition.

### Phase 1 — Deliver Vocabulary Starter

Move the accepted Lexicographic Entry composition from the isolated Design Lab into the supported production theme and generation path.

Prefer existing Header, component arrays, renderers, schema, and runtime behavior. Do not create a dictionary-specific renderer or introduce nested layout configuration to reproduce the prototype.

**Exit conditions:**
- A user can generate the card through the existing generator.
- Front and Back render representative real Anki fields, including optional and missing content.
- Term, Definition, Example, Mnemonic, and optional Rich Content have a coherent reading hierarchy.
- Existing repeatable controls, User Actions, active/selected behavior, answer scrolling, and audio/media behavior are preserved.
- Narrow-screen and desktop layouts are reviewed; Light and Night Mode remain legible.
- The owner confirms the generated card works in Anki.

**Owner review checkpoint — 2026-12-21:** The owner confirmed that the production Editorial CSS now visually matches the approved Concept A composition after the scoped-selector repair in PR #116. Treat this as acceptance of the initial Vocabulary Starter visual baseline. It is not a claim that every content stress case or Anki client combination has been exhaustively checked; preserve targeted manual checks for scenarios affected by later changes.

### Phase 2 — Consolidate the Editorial foundation (first theme) — completed 2026-12-21

Use the production Vocabulary Starter as the first implementation proof. Refine the Editorial theme's own semantic token roles, typography scale, reading measure, spacing rhythm, surfaces, controls, active/focus states, and responsive rules within the existing scoped CSS pipeline.

This phase is about finishing a coherent **typographic / editorial theme**, not designing a universal visual system for every future theme. Extract only the structural hooks that components genuinely share (markup, semantic classes, and interaction states). Keep Editorial-specific values and composition in Editorial CSS. Do not introduce a theme runtime, plugin API, or generic composition layer.

PR #119 completed the source-organization part of this phase: the Lexicographic Entry composition is split into five ordered CSS modules, while shared Editorial assets remain separate and the generated stylesheet retains the same cascade and output behavior. Together with the accepted Vocabulary Starter visual baseline, this establishes a stable Editorial foundation without making the Lexicographic layout mandatory for other component families.

**Exit condition met:** Vocabulary Starter remains visually accepted, and its theme-wide foundation is separated from Lexicographic-specific heading, control, and reading-composition rules.

### Phase 3 — Deliver Collection in Editorial — CSS implemented; Anki review pending

Design around structured data, scanability, alignment, and the relationship between values and labels/actions. Reuse shared Editorial typography, spacing, semantic states, and responsive rules where appropriate, but do not copy the Lexicographic Entry layout or its heading grid.

Treat Collection, Categorize, and Sequence as related members of an interactive-item family: they share recognizable item, focus/selection, and result-state semantics, but they must retain task-appropriate compositions. Collection presents typed data; Categorize maps choices to one or more categories; Sequence compares ordered positions. A Multiple Choice pattern is a useful related reference for single- or multi-answer selection, but it does not imply a new component or runtime in this phase. The shared visual language should distinguish neutral, selected/focused, correct, incorrect, and missed-correct states without relying on color alone. Categorize is a many-to-many assignment task: the Front edits one question against a flat, multi-select category pool; Overview is a separate read-only view of every question and its current assignments; Back shows the results for every question together. Keep category focus distinct from selection, question navigation distinct from category navigation, and do not invent tabs or nested category groups. The Back concept should make matched links, missed correct links, and extra selected links explicit; show the category pool once rather than repeating neutral distractors under every question.

Begin with static SVG mockups rather than a browser preview. Use the existing Structured Choices and SQL Clause Order examples to show the actual Collection Front/Back transformations. For Categorize, use a dedicated three-view study: Front editing one question, Front Overview showing every question with its current selections, and Back showing every question's result. Include both a wide card and a narrow-phone composition. The SVGs document layout only; they do not simulate Anki parsing, selection, persistence, or interaction.

Keep this phase presentation-focused. Do not change Collection parsing, selection, ordering, schema, rendered markup, runtime, or User Action behavior unless a separate defect is discovered and approved. The production implementation adds a Collection-only, card-scoped CSS asset with open rows, quiet dividers, a tabular numeric gutter, serif text, and compact boolean source-data markers. The Back-side component is open rather than an inset panel. Collection keeps its task-specific composition and does not inherit the Lexicographic heading grid. Markup and the data/runtime contract are unchanged. The remaining owner check is the targeted Anki procedure: representative Structured Choices and SQL rows, narrow phone width, and Night Mode.

**Exit condition:** a generated Collection card works with representative structured data and remains readable and usable on narrow screens.

### Phase 4 — Deliver Categorize in Editorial

Implement the owner-reviewed information architecture documented in [Categorize — information architecture and cross-activity review](CATEGORIZE_INFORMATION_ARCHITECTURE.md). Preserve the existing many-to-many assignment behavior.

- **Front editing:** show one current question and the complete flat category pool. Remove the duplicate “Selected answers” summary. Put Previous / question count / Next beside the current question label; keep Overview in the contextual header. Use a checkbox for the selected relation and a distinct full-row focus treatment for the current category. Suppress the generic outer active-section rail for Categorize only.
- **Front Overview:** show every question as a parent item and current category assignments as indented child values. It remains read-only; selecting a question returns to editing it, and toggling Overview returns to the prior question.
- **Back results:** make a question → category hierarchy the primary view. Show selected-correct, missed-correct, and selected-extra categories as individual labelled children; group all neutral unselected categories into a labelled child row without omitting names. Keep the question-by-category matrix as a collapsed secondary “Matrix overview” disclosure.
- **Cross-family boundary:** Collection remains a typed-record list; its boolean/number cells are stored data, not learner selection. Sequence remains an ordinal reorder task with a drag handle and position comparison. Share Editorial typography, touch/accessibility rules, and semantic clarity, but do not impose Categorize controls or layout on either family.

The hierarchy and matrix must be derived from the same existing attempt/evaluator arrays. Do not change schema, answer model, Selection Engine, evaluator, persistence, Python generator, Collection, Sequence, or User Action mappings. Preserve the existing Front/Back lifecycle and AnkiMobile scroll clearance.

**Exit condition:** the generated Categorize card has a concise Front editing view, a useful hierarchical Overview, a hierarchy-first Back with a secondary matrix, and clearly distinguishable selection/focus/result states on desktop and narrow mobile screens.

### Phase 5 — Deliver Sequence in Editorial

Apply the visual rules in [Sequence — Editorial visual harmonization](SEQUENCE_EDITORIAL_HARMONIZATION.md). Sequence keeps its task-specific ordinal reorder model:

- **Front:** one open ordered list, with the selected row clearly identified as the current move target. Keep the drag grip separate from the text selection/scroll surface. Use the same quiet serif hierarchy, paper canvas, and horizontal row dividers as Concept A.
- **Back:** open position rows comparing submitted and canonical items. Use compact sans-serif role labels, serif values, and restrained correctness symbols. Stack the two values on narrow screens.
- **Focus / drag states:** selected and focused rows use a soft surface between horizontal rules, not a left-side accent stripe. The insertion target remains visually distinct while dragging. Preserve the 44px grip target and AnkiMobile result scroll clearance.

Share the Editorial visual language with Lexicographic Entry and Categorize, but do not copy Categorize's checkbox / hierarchy semantics or introduce a generic Activity layout.

**Exit condition:** a generated Sequence card preserves ordering, drag-only handle behavior, controller navigation, persistence, and AnkiMobile scrolling while visually belonging to the same Editorial theme on wide and narrow screens.

### Phase 6 — Complete supporting components in Editorial

Review each component in the card family where it is used:

- **Hint:** progressive disclosure and reveal controls. PR #128 merged the conditional `hint.css` styling: an open, rule-bounded row with a quiet progress count, 44px touch target, subtle next-step cue, and visibly muted terminal disabled state. The focused Anki review remains pending.
- **Regex Input / answer checking:** PR #129 introduced reading-style prompts, an open underline input with visible focus, and three distinct answer-underline styles (solid, dashed, dotted). PR #130 corrects the Back example to question → answer, strengthens typography on the actual question-list wrappers, and applies the same horizontal active-section treatment used by Hint. Input persistence, prompt selection, comparison, and no-status-text behavior remain unchanged. Targeted Anki review remains pending.
- **Rich Content:** user-supplied HTML, images, and audio without unnecessary framing or destructive global styling.

These components do not need one shared composition merely because they share the visual foundation.

**Exit condition:** each supported scenario works in a generated card and does not disrupt its surrounding content or interaction.

### Phase 7 — Editorial theme release review

Review all delivered families together for consistency and regressions within the first, typographic theme. Confirm generator output, representative real-field content, responsive behavior, and Light/Night Mode. Run targeted automated checks and only the manual Anki scenarios affected by the changes.

**Exit condition:** the owner confirms the supported card families work in Anki and form a coherent Editorial theme. A full client matrix is not required unless a concrete compatibility issue calls for it.

### Phase 8 — Design the Retro / Brutalist theme

Start this phase only after the Editorial theme is complete and accepted. The owner identified [Obsidian Aubade](https://github.com/DuckTapeKiller/obsidian-aubade) as a reference. Treat it as a source of design principles, not a stylesheet to transplant.

Explore and agree a distinct Anki-card visual direction based on selected principles:

- Strict geometry and square corners rather than rounded, soft surfaces.
- Strong, deliberate borders and high contrast, with colour used semantically.
- Tactile controls with offset, hard-edged shadows and a clear pressed state.
- Monospaced typography for selected interface/meta roles, paired with a body face that remains comfortable for reading.
- Optional restrained pinstripe / patterned heading details where they reinforce hierarchy rather than decorate every section.
- Its own coherent Light and Night palettes.

Aubade styles the entire Obsidian application; this project styles only the content region inside an Anki card. Do not reproduce Obsidian panes, tabs, sidebars, workspace chrome, or mobile navigation. Do not copy the full Aubade CSS bundle or embed its entire font collection. Select only suitable typefaces after checking their licence, offline availability, and generated bundle-size cost.

**Deliverable:** an approved Retro / Brutalist card concept using the same representative content and interaction cases as Editorial, before production CSS is changed.

### Phase 9 — Implement the second theme

Add the Retro / Brutalist theme as a separate CSS asset set. Reuse existing component HTML, field parsing, JS runtime, semantic component classes, and interaction-state attributes. The second theme must not inherit Editorial's typography, palette, corner radii, heading layout, or surface decisions accidentally.

Only when its visual design is accepted, extend the existing `theme` selection from the current `editorial` value to a second explicit theme identifier. Keep theme selection simple and validated; do not add a generic theme API, per-component skin DSL, or a proliferation of visual configuration settings.

Deliver the same card families under the second theme, preserving their task-specific compositions and all existing Anki interaction semantics.

**Exit condition:** both themes can generate the same representative card families from the same configs and data, with each theme maintaining its own coherent visual identity.

### Phase 10 — Multi-theme release review

Review both themes side by side across Vocabulary Starter, Collection, Categorize, Sequence, and supporting components. Check Light/Night Mode, narrow and desktop layouts, focus/selected/error states, touch targets, reduced motion, media, and long content. Confirm that shared component/runtime changes do not cause visual regressions in either theme.

**Exit condition:** the owner confirms both distinct theme directions work in Anki and remain recognisably different without diverging in component behavior.

### Working rules and scope control

- A phase is complete only when its generated Anki card meets its exit conditions; a mockup alone does not count.
- Work one family at a time, with focused PRs and explicit affected behavior.
- Preserve established schema, field parsing, Front/Back order, User Action mappings, focus/selected semantics, Anki answer-scroll behavior, reduced-motion support, and 44px minimum interactive targets unless separately agreed.
- Reuse component markup and semantic state hooks across themes, not one theme's visual treatment or composition. Editorial and Retro / Brutalist must remain distinct visual systems.
- Keep the first theme focused: finish Editorial before starting Retro / Brutalist.
- Do not bundle visual delivery with configuration cleanup, broad refactors, or speculative architecture.
- Phase 0 was closed by the owner's representative Anki review on **2026-12-21**. The initial Vocabulary Starter / Concept A production visual baseline was accepted by the owner on **2026-12-21** after PR #116 corrected the CSS scope selectors. This does not imply exhaustive cross-client or stress-case QA.
- Phase 2 — Consolidate the Editorial foundation — was completed on **2026-12-21** after PR #119 split Lexicographic Entry CSS into ordered source modules without changing the generated stylesheet behavior. Categorize's information architecture and Editorial harmonization were delivered in PRs #123 and #124; Sequence's Editorial harmonization was delivered in PR #125. Phase 3 — Collection's current visual pass — has its production CSS implementation; targeted Anki review remains pending. The Structured Choices treatment preserves booleans as source-record properties, not learner checkboxes; SQL ordering uses a quiet numeric position gutter. Collection does not inherit the Lexicographic heading grid. The owner recorded a future idea to reconsider Collection as a first-class component; this does not approve removal or migration. Supporting components (Hint, Regex Input/Answer Reveal, and Rich Content) are the active Phase 6 work.
- The planned second theme is **Retro / Brutalist**, inspired by selected principles in [Obsidian Aubade](https://github.com/DuckTapeKiller/obsidian-aubade). It is a separate future theme, not a variant of Editorial. The project reuses component markup and runtime, while each theme owns its CSS and visual language.
- The generator currently supports only `theme: "editorial"`. Add a second theme identifier only when the Retro / Brutalist design is ready to implement; do not build a speculative theme framework in advance.
- Keep the shared Editorial layer distinct from Lexicographic-specific composition; do not copy the vocabulary heading/control layout onto Collection, Categorize, or Sequence.
- The Theme Preview Lab is a development-only aid. Its initial implementation is present, but further development is parked; it is not part of the normal generator or its runtime dependencies.
