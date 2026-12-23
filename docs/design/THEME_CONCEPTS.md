# Visual concepts for Editorial and Aubade

> **Status: draft for owner review.** These SVGs are visual conversation starters, not approved CSS specifications or a claim that the current themes already match them.

Both concepts use the same vocabulary content so the comparison is about visual language rather than different information.

![Editorial theme concept](EDITORIAL_THEME_CONCEPT.svg)

![Aubade theme concept](AUBADE_THEME_CONCEPT.svg)

## Editorial — an open reading surface

- The page itself is the reading surface; content is not placed inside a stack of nested cards.
- Serif typography carries the term and reading content. Labels and metadata stay quiet.
- Thin horizontal rules establish sequence and grouping without enclosing each paragraph.
- The Front is sparse. The Back reads in a deliberate order: term anchor, meaning, context, memory cue.
- Controls are present but visually subordinate to the content.
- The light palette is warm and paper-like; Night Mode should preserve the same hierarchy without turning into a high-contrast black panel.

## Aubade — a geometric review instrument

- The task has a clear, square-edged boundary. Geometry and alignment carry the structure.
- Zero-radius corners and strong structural borders are defining features, not optional decoration.
- Interface labels use a compact monospace voice; long reading content uses a readable sans-serif.
- Content remains open inside the main boundary. Do not put every sentence or list item in its own box.
- Hard, directional shadows belong to actual controls only; pressed controls visibly flatten or move.
- The Gunmetal light/night palettes should feel strong but remain comfortable during long review sessions.

The Aubade direction adapts the principles of [DuckTapeKiller/obsidian-aubade](https://github.com/DuckTapeKiller/obsidian-aubade) for Anki rather than copying Obsidian panes, navigation, or editor chrome. See the existing [Aubade v4 design contract](../plans/AUBADE_THEME_V4.md).

## Shared acceptance principles

1. Long values must use the available reading width and remain readable; a word field may contain a sentence.
2. No nested vertical scrollbars, clipped text, or page-level horizontal overflow.
3. Front and Back must communicate their roles immediately, while each component family keeps its own appropriate composition.
4. Controls remain visible and usable by touch and keyboard; hover is never required.
5. Focus, selected, disabled, correct, and incorrect states remain distinguishable without color alone.
6. Light and Night modes preserve hierarchy, contrast, and long-session comfort.
7. Reduced-motion preferences are respected.

## Decisions to align before theme implementation

- How open or bounded should the overall reading surface feel?
- How much of the hierarchy should come from typography, and how much from borders or surfaces?
- Which controls should be quiet text actions, and which deserve a tactile button treatment?
- What should happen when optional fields are absent or unusually long?
- How should each theme handle the same content on a narrow phone screen and in Night Mode?

Do not treat differences in these illustrations as schema or renderer requirements. Resolve the visual direction first, then translate the agreed decisions into scoped theme CSS and measurable Preview cases.