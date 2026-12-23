# Vocabulary Back — theme concept direction

These concepts use the same content and mobile artboard so the visual languages can be compared directly.

## Shared content hierarchy

1. Term — stable lexical anchor.
2. Meaning — the primary answer and strongest reading element.
3. In context — one example at a time, with quiet step navigation.
4. Memory cue — secondary supporting information.

The examples are illustrative content, not a new component or a new template contract.

## Editorial — open lexicographic page

- Warm paper surface and generous but controlled whitespace.
- Serif typography carries the vocabulary and reading content.
- Meaning is the strongest element after the term.
- Labels are small, muted and lightly tracked; they should orient, not compete.
- Sections are separated by a single hairline. No nested cards or decorative list bullets.
- Example navigation is inline and quiet.
- The whole page should feel like a compact dictionary entry, not a dashboard.

## Aubade — precise reading instrument

- Gunmetal-inspired neutral surface, dark ink and a restrained warm accent.
- Square geometry and strict alignment; mono labels provide instrumentation.
- Body content stays open and readable in a humanist sans-serif.
- Structural emphasis comes from a clear outer boundary and selective separators, not a box around every field.
- Hard offset depth is reserved for one primary action. Secondary navigation remains plain.
- The accent is a signal, not a large background fill.

## Guardrails before CSS implementation

- Keep the existing Content component, markup contract and feature IDs.
- Suppress decorative list markers only in the relevant Content presentation; preserve semantic list markup and meaningful ordering.
- Do not change shared base CSS or legacy v3 output.
- Compare both themes with the same fixtures at phone and desktop sizes.
- Add preview assertions for unwanted markers, internal scrolling and overflow; use screenshot review for visual quality because geometry tests alone cannot judge taste.
- Respect reduced motion, keyboard focus and no-hover interaction.
