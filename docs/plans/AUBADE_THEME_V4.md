# Aubade — Component Mode v4 Theme Design

> **ELI5 —** Aubade is the second visual language for v4. It should feel like a precise, tactile instrument: sharp geometry, clear boundaries, strong type hierarchy, and controls that visibly respond to input. It must remain comfortable for long Anki review sessions.

## 1. Reference and intent

Primary reference: [DuckTapeKiller/obsidian-aubade](https://github.com/DuckTapeKiller/obsidian-aubade).

This theme is an adaptation inspired by Aubade, not a port of its Obsidian UI and not a pixel-for-pixel copy. Reuse its visual principles and recognizable cues while designing specifically for the reading and answering rhythm of Anki cards.

Aubade and Editorial must remain distinct:
- **Editorial:** open, lexicographic, typography-led reading surface.
- **Aubade:** geometric, high-contrast, tactile instrument.

## 2. Design principles

1. **Strict geometry.** Zero-radius corners. Avoid pills, rounded cards, soft gradients, and glass effects.
2. **Visible structure.** Use crisp borders and alignment to communicate grouping, hierarchy, and interaction boundaries.
3. **Tactile controls.** Interactive controls may use hard, directional shadows and a pressed displacement. This treatment is reserved for actual controls, not every content block.
4. **Content before chrome.** Reading content remains the dominant visual layer. Do not wrap every definition, sentence, list row, or hint in a separate bordered box.
5. **Fast scanning.** Question, answer, supporting detail, metadata, and control labels must have distinct typographic roles.
6. **Long-session comfort.** Strong contrast does not mean maximum black/white everywhere. Use the reference's muted Gunmetal surfaces and readable text contrast; avoid large saturated fills and unnecessary visual noise.
7. **Responsive by default.** Desktop width may be constrained for comfortable line length; mobile content must fit the viewport without horizontal scrolling.

## 3. Palette

Use Aubade's default Gunmetal direction as the initial palette, adapted to the card scope:

| Token role | Light | Night |
|---|---|---|
| Canvas | `#BFC8CF` | `#303841` |
| Secondary surface | `#9DB2BF` | `#222831` |
| Main text | `#323232` | `#B3B3B3` |
| Strong border | `#323232` | `#4A5869` |
| Muted border | `#71818B` (adapted) | `#3B4652` (adapted) |
| Selection / active | `#7ABDAA` | `#1A4A5C` |
| Highlight | `#FFE082` | `#5E2B2B` |

The first implementation ships one coherent light/night pair. Do not reproduce Aubade's many Obsidian palette presets or introduce a theme-settings system: the existing v4 contract selects one packaged theme at generation time.

State colors must be checked against their actual foreground/surface combinations. Correctness and error must remain distinguishable without relying on color alone.

## 4. Typography

- Use a compact monospace face/stack for interface labels, section eyebrows, indices, and control text.
- Use a highly readable sans-serif stack for long-form card content. Do not force paragraphs or definitions into monospace merely to imitate a terminal.
- Term/question and answer hierarchy should come from size, weight, spacing, and placement—not from excessive uppercase or bold.
- Keep line height comfortable for long definitions and examples.
- Avoid bundling or copying font binaries from the reference in the first implementation. Use robust system fallbacks; custom font packaging can be evaluated separately if it proves necessary and licensing is clear.

## 5. Geometry and surfaces

- Radius: `0` throughout the theme.
- Strong structural border: target `2px`, matching Aubade's signature.
- Thin separators may be used where a full 2px frame would create excess visual weight.
- Content groups should generally be open or use one shared outer boundary; avoid nested bordered panels.
- Hard shadows are reserved for buttons and clearly actionable targets. Initial offset: `4px`; hover may lift slightly on hover-capable devices; pressed state removes/lower the shadow and translates the control by the matching amount.
- No decorative shadows on reading surfaces.

## 6. Component-family composition

The theme must explicitly account for all current v4 feature IDs:

| Feature | Aubade treatment |
|---|---|
| `content` | Open reading flow; strong section dividers; tables receive crisp grid lines; list markers and hierarchy remain readable. |
| `relation` | Options are clearly bounded targets; selected/focused states are unmistakable; do not make the entire card look like a button grid. |
| `reorder` | Distinct row boundaries and a separate drag handle; submitted order and evaluation states remain easy to scan. |
| `answer` | Input is a strong, square-edged control; prompt remains visually primary; feedback is explicit and non-color-only. |
| `reveal` | Progressive disclosure controls use tactile treatment; revealed content stays in the reading flow. |
| `anki_cloze` | Cloze emphasis is typographic and high-contrast without introducing a heavy box around every deletion. |
| `randomized_cloze` | Same visual language as native cloze, while preserving the existing randomized-cloze output and state semantics. |

Different task families may use different compositions. Shared tokens do not require identical layouts.

## 7. Interaction, accessibility, and motion

- Preserve all semantic markup, state classes, keyboard behavior, and runtime behavior supplied by components.
- Keep visible keyboard focus with a high-contrast outline that is not confused with the selected state.
- Maintain at least 44px practical touch targets for controls where the component allows it.
- Do not depend on hover for meaning or access; gate hover-only decoration behind hover-capability media queries.
- Respect `prefers-reduced-motion`; press feedback must remain understandable without animation.
- Selected, focused, correct, incorrect, disabled, and missing states must remain visually distinct.

## 8. Scope and implementation constraints

- Package the theme at `src/anki_template_generator/assets/themes/aubade/`.
- Use the existing manifest v1 and Theme API. Declare all seven feature IDs explicitly, including empty arrays if a family needs no extra stylesheet.
- Every stylesheet must use `__ATG_CARD_SCOPE__` and remain scoped to the generated card.
- CSS only: no new JavaScript, schema changes, renderer changes, runtime branches, note-data changes, or dependencies.
- Do not modify Editorial assets or visual decisions.
- Do not copy Obsidian-specific navigation, panes, dashboards, or editor chrome into Anki cards.

## 9. Delivery sequence

1. Add this design contract and use it as the review target.
2. Add the Aubade manifest and shared foundation tokens.
3. Style component families in focused PRs, beginning with Content and then interactive task families.
4. Verify discovery, manifest feature coverage, scoping, CLI generation, canonical examples, and clean wheel packaging through focused automated tests.
5. Review the generated preview at desktop and narrow/mobile widths. This is not a substitute for later Anki client QA, which remains a separate step.

## 10. Reference

- [Aubade repository and README](https://github.com/DuckTapeKiller/obsidian-aubade)
- [Aubade source stylesheet](https://github.com/DuckTapeKiller/obsidian-aubade/blob/main/theme.css)
- [Aubade light screenshot](https://github.com/DuckTapeKiller/obsidian-aubade/blob/main/screenshot-light.png)
- [Aubade dark screenshot](https://github.com/DuckTapeKiller/obsidian-aubade/blob/main/screenshot.png)
