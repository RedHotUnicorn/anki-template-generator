# TODO

## P1 — follow-up improvements

- [ ] Generalize preservation of Anki-generated HTML wrappers to every HTML-mode repeatable list, not only the current special cases. Verify against markup produced by Anki's editor.
- [ ] Move responsive image sizing into shared repeatable-list CSS so images inside definition, example, and mnemonic items also fit narrow/mobile screens.
- [ ] Decide whether progressive Hint levels should default to `order: "original"` rather than random; align validation, examples, docs, and tests after the product decision.
- [ ] Define and document the `field_content` capability matrix consistently across components (including Regex Input question items); reject descriptors that a component does not actually use.
- [ ] Clarify whether `item_style` is a supported CSS extension hook. Either document available styles/custom CSS behavior or validate values against supported styles.
- [ ] Decide what `content_hint` means in Custom HTML Mode: make it affect validation, or document/remove it as informational metadata.
- [ ] Refresh the status/architecture docs and record actual Anki Desktop/mobile manual QA results after the pending examples and PRs are checked.

