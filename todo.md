# TODO

## Verification
- [ ] Manual Anki Desktop QA for Component Mode and Hint (empty field, one/multiple levels, stop/cycle, Night Mode).
- [ ] Check AnkiDroid/AnkiMobile rendering and interactions.
- [ ] Rebuild and inspect a wheel after the latest Hint/runtime asset changes.

## Future features
- [ ] **Cloze component:** support Anki's `{{cloze:Field}}` filter and document the required Cloze note type.
- [ ] **Regex answer input:** one input, a separate regex field, JavaScript validation, and clear handling of invalid patterns.

## Deferred product/design ideas
- [ ] Revisit the Universal Content Model proposal when new field formats are needed.
- [ ] Consider dedicated Image/Audio components and media handling.
- [ ] Refine Term colors and card layout after manual Anki review.
- [ ] Prepare additional reusable visual compositions.
- [ ] Review accessibility: heading order, focus visibility, contrast, and control labels.

## Maintenance
- Refactor large validators/tests only when a concrete change makes that useful.
