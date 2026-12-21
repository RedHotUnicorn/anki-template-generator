# Editorial Collection concept

This is a static composition study for Phase 3 of the Visual Redesign. It is intentionally built as SVG rather than a browser-rendered prototype: no Playwright setup, preview runtime, or generator changes are needed to review spacing and hierarchy. The sample question wording is illustrative; the SQL prompt and the example Collection values come from the existing examples.

## Files

- `collection-editorial-wide.svg` — desktop-width Front/Back layouts for Structured Choices and SQL Clause Order.
- `collection-editorial-narrow.svg` — narrow phone-width versions of the same examples.

## Design proposal

- Treat Collection as a structured reading list, not as a stack of nested cards.
- Use open rows with quiet horizontal dividers; reserve surfaces for meaningful states rather than every row.
- The displayed “Options” / “Answer key” captions are optional component labels, enabled only for the concept; they are not automatic headings or column headers.
- Keep typed values in a stable narrow gutter: correctness markers for boolean columns and tabular numeric positions for number columns.
- Let long text wrap naturally in the content column without pushing the typed-value gutter out of alignment. The narrow SVG includes an explicitly illustrative long-cell stress row.
- Keep the list itself task-specific. Do not copy the Lexicographic Entry heading grid or its prose-section composition.
- Do not invent column headers: the current Collection renderer emits only the configured visible cell values.
- Preserve the existing Front/Back data contract: Front may hide correctness/position values, Back reveals or sorts them, and the same selected rows are restored across the pair.

## Scope and limitations

These SVGs illustrate static layout only. They do not model Anki template rendering, runtime row selection, ordering, persistence, touch behavior, or card scrolling. They do not propose changes to the schema, component markup, JavaScript, or production CSS.

After the composition is accepted, the implementation should remain presentation-only. The generated card must then be checked in Anki for the affected layouts; SVG review is not a substitute for that final check.
