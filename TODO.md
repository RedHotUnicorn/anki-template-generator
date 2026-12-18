# Follow-up register

## Remaining product decision

- [ ] **Hint ordering default:** Hint currently defaults to random order, while both examples explicitly request `original`. Because Hint reveals progressive levels, the recommended default is `original`; explicit `order: "random"` should remain available. Treat this as a small product-default decision, not an architecture blocker.

## Deferred visual polish

- [ ] In one later shared styling pass, reduce the Sequence handle's highlighted height to match its row and review the selected/active handle treatment. Do not mix this into runtime work.
- [ ] Review the Editorial token pilot across the remaining components as one coherent visual pass, rather than scheduling per-component device checks.

## Optional, targeted QA

- Collection parsing/appearance, the Diagnostics overlay, and Hint behavior have component-specific procedures in `docs/TESTING.md`. They are not mandatory blockers for closing the current architecture audit; run those checks when a feature is actively being changed or a concrete issue is reported.
- Broader WebView/client-matrix review is similarly targeted, not an open-ended requirement to test every component on every client.

## Deliberately deferred

- Do not extract the duplicated Activity/Sequence DOM helpers until a third concrete caller or a clear maintenance benefit appears.
- Split large modules only when a specific responsibility boundary is demonstrated; do not refactor by line count.
- Localization, multiple Sequence lists, richer Sequence rows, and additional Activity types remain future product work, not P2 completion criteria.

## Resolved in the current implementation

- Repeatable list splitting now preserves and reopens nested HTML wrappers across item separators; the Node-backed runtime test covers nested wrappers.
- Shared repeatable-list CSS already constrains images to `max-width: 100%` and preserves their aspect ratio.
- `item_style` is a validated CSS modifier-class extension hook; its contract is documented in `docs/ARCHITECTURE.md`.
- `content_hint` in Custom HTML Mode is informational metadata only; this behavior is documented in `docs/ARCHITECTURE.md`.
- The `field_content` consumer check and capability matrix are being completed in PR for `fix/field-content-consumer-validation`.
- Categorize's recent owner-reported client checks are recorded in PR #70; Sequence's corresponding records are in merged PRs #67 and #68.
