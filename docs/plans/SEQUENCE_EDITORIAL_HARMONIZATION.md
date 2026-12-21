# Sequence — Editorial visual harmonization

**Date:** 2026-12-21  
**Reference:** Approved Concept A — Lexicographic Entry, with the completed Categorize Editorial pass as a sibling implementation  
**Scope:** Sequence CSS, design documentation, and visual regression coverage. Sequence markup and runtime behavior remain unchanged.

## Goal

Make Sequence recognisably part of the same Editorial Anki theme as Vocabulary Starter and Categorize, while preserving the distinct semantics of an ordinal reorder task.

The shared language is calm paper canvas, quiet metadata, serif content typography, open rows, thin horizontal rules, local controls, responsive reading, and a restrained semantic palette. It is not a shared Activity screen layout.

## Sequence-specific model to preserve

- The selected row is the current item / move target.
- The grip control (⠿) is the drag target. The text area remains available for selection and normal page scrolling.
- Keyboard/controller actions 2/3 move focus between items; 4/5 move the selected item up/down.
- On Back, each ordinal position compares the submitted item against the canonical item.
- Back result focus is row-based and must keep the active result visible above AnkiMobile's native Bottom Bar.

Do not turn the row into a Categorize-style checkbox. The state is ordinal selection/move focus, not a many-to-many relation.

## Visual rules transferred from Concept A

| Concept A rule | Sequence application |
|---|---|
| Quiet secondary metadata | Item count and helper instruction are compact and subordinate to the task title. |
| Serif primary content | “Arrange the items”, list values, Back heading, submitted/correct values use the Lexicographic serif roles and restrained sizes. |
| Open sections | Front order list and Back position results use simple rows, not rounded white cards. |
| Thin horizontal dividers | Row boundaries are horizontal rules; no decorative outer row borders. |
| Active section bounded by horizontal markers | Selected move target and focused Back result use a soft tint between horizontal active rules. No left-side green rail. |
| Local, touch-sized controls | The grip keeps an independent 44px drag target; row value remains a separate 44px selection target. |
| Selective semantic accent | Correct/incorrect is explicit through ✓ / × and restrained status colours, not coloured side rails. |

## Front composition

- Keep “Arrange the items” as the visible task heading and the item count as quiet metadata on the same row.
- Keep the helper instruction concise and subordinate.
- Show a single open vertical list with one horizontal divider between items.
- The selected item is visibly tinted and bounded above/below by active rules. Its drag grip is slightly more prominent, but the row does not receive a left stripe or card border.
- Keep the grip visually distinguishable as the drag-only control. Do not apply touch-action: none or drag cursor styles to the text/value button.
- Preserve the existing shuffled order and do not display canonical numeric positions on Front.

## Back composition

- Replace the white summary panel with an open Editorial result heading and a compact position score.
- Each result is one open ordinal row: position number, submitted/correct comparison, and correctness symbol.
- The comparison labels (“Your item”, “Correct item”) are compact sans-serif metadata; values use serif content typography.
- On wide screens, submitted and expected values sit in two balanced columns.
- On narrow screens, the values stack to preserve readable line width and avoid a cramped two-column comparison.
- A focused result uses the same horizontal active-section treatment as the Front selected row.
- Correctness remains distinguishable by glyph and label/meaning, not colour alone.
- Preserve result scroll clearance for AnkiMobile.

## Boundaries

- CSS-only; no Sequence JS, DOM, parser, schema, selection model, state, persistence, keyboard mapping, or User Action changes.
- No changes to Categorize or Collection.
- No shared generic Activity abstraction.
- No theme-token or Night Mode palette changes. Existing semantic tokens provide light/dark values.

## Verification

Automated CSS checks guard:
- shared Editorial body token and serif hierarchy;
- 44px drag handle and independent touch behaviour;
- horizontal selected/focused treatment;
- drop-target marker;
- no rounded card/panel treatment or coloured left rails;
- AnkiMobile result scroll clearance.

Existing Node-backed tests continue to cover selection, focus versus movement, drag lifecycle, auto-scroll, persistence, User Actions, and Back result navigation.

Manual Anki acceptance remains necessary for:
1. Front in Desktop and AnkiMobile, including text tap vs grip drag.
2. Selected item and drop-target states while dragging.
3. Long item labels and a large list.
4. Back fully correct, partially correct, and incorrect sequences.
5. Result navigation to the final row above AnkiMobile's Bottom Bar.
6. Night Mode and narrow phone width.

The browser smoke and unit tests do not replace the final Anki WebView check.
