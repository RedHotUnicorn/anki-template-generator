# Integrated Editorial review

**Date:** 2026-12-22  
**Status:** Editorial source-level review completed on 2026-12-22; no immediate production change identified. This report is scoped to Editorial and predates the later implementation of Aubade.

## ELI5 summary

The retained card families use one coherent visual language without being forced into one layout. Reading cards share typography, spacing, palette, and section behavior. Categorize and Sequence retain different interaction structures because they ask the learner to do different things. The source review found no release-blocking inconsistency that justifies changing production CSS or JavaScript now.

This review does not claim that the assistant rendered cards inside Anki. It combines source inspection with the owner-confirmed manual checks already recorded in the project.

## Scope

Reviewed canonical examples:

- `01-basic-text` — ordinary reading card.
- `02-cloze-native` — Anki’s native Cloze filter.
- `03-text-rich` — Vocabulary / Lexicographic Entry, repeatable lists, Hint, Rich Content, and configured user JavaScript.
- `04-answer-regex` — Regex Input and paired Back-side Answer Reveal.
- `06-categorize` — many-to-many categorization Activity.
- `07-reorder` — Sequence / ordered-list Activity.

Collection (`05-collection`) is excluded from the retained release target. It is frozen legacy scope pending the intended future deactivation/migration. Its existing schema v3 behavior and example remain available for compatibility.

Inspected the example configurations, component renderers and registry, Component Mode generator, runtime assembly/resources, Editorial CSS assets, and the corresponding Python/Node test modules. No production files were changed by this review.

## Findings

### 1. Visual hierarchy and typography

The shared Editorial foundation is separated from the Lexicographic Entry composition. The shared layer owns the card shell, semantic tokens, common control/focus states, and Night Mode. The five Lexicographic modules own the vocabulary-specific reading layout; they do not impose their section-heading grid on Categorize or Sequence.

The reading path remains legible and restrained:

- Term acts as the visual anchor on Front and a smaller identity cue on Back.
- Definitions and examples render as open reading content, not nested cards.
- Mnemonic remains secondary through typography.
- Rich Content receives bounded image sizing, safe overflow handling, and Anki-native replay styling, while authored field markup remains under the author’s control.
- Repeatable-list controls remain associated with their list and present even when labels are hidden.

This structure supports a high-frequency review workflow: the primary content is visually dominant, while field labels, progress, and controls remain quieter.

### 2. Semantic palette and Night Mode

The Editorial foundation defines 74 custom properties: 55 color tokens and 19 non-color tokens for typography, spacing, radius, controls, and focus geometry. All 55 color tokens have corresponding Night Mode values. No undefined CSS variable references were found in the reviewed Editorial assets.

Representative text contrast calculations:

| Role | Light | Night |
|---|---:|---:|
| Main body text | 13.13:1 | 12.77:1 |
| Heading text | 11.56:1 | 13.66:1 |
| Secondary text | 6.88:1 | 11.21:1 |
| Muted text | 4.81:1 | 7.42:1 |
| Error text on semantic error surface | 4.82:1 | 4.74:1 |
| Success text on semantic success surface | 5.07:1 | 5.87:1 |

The sampled normal-text pairs meet the 4.5:1 WCAG contrast baseline. The Light focus ring against the card canvas is 3.24:1; Night is 8.25:1. Selection is not conveyed by a low-contrast border alone: Categorize also uses checkbox/check state and Sequence uses explicit selected-row state; correctness has separate status symbols/text.

These are calculations for the listed token pairs, not a claim that every possible authored HTML combination has been audited.

### 3. Component-family boundaries

**Basic Text and Native Cloze.** Basic Text is the no-interaction baseline. Native Cloze emits Anki’s `{{cloze:Field}}` filter and does not add a JavaScript runtime. Cloze behavior remains Anki’s responsibility.

**Vocabulary / Repeatable / Hint.** Repeatable lists share parsing and navigation behavior, while Definition, Example, and Mnemonic retain distinct semantic item styles. Hint is a separate progressive plain-text reveal component. Its runtime and presentation are conditionally included; the existing order/stop/cycle behavior remains independent from ordinary repeatable-list randomization.

**Regex Input / Answer Reveal.** Front input and Back answer feedback are paired through a stable component ID. Question choice and typed input use guarded storage access; unavailable storage has a documented fallback. Correct, incorrect, and invalid-pattern states use distinct underline styles rather than status prose alone.

**Categorize.** The task remains a many-to-many assignment: one current question, one flat multi-select pool, a read-only Overview, and hierarchical Back evaluation. The selected relation and current keyboard/controller focus are separate states. The renderer exposes button labels and state attributes, while the component keeps its own selection/evaluation model.

**Sequence.** Sequence remains a separate ordinal reorder task, not a Categorize mode. It uses stable row IDs, numeric canonical ordering, a separate drag handle and value target, persisted ordered attempts, and per-position Back evaluation. Its focus/navigation model is separate from row movement.

The Activity implementations share only justified low-level helpers such as attempt persistence and table tokenization. No generic Activity Engine or shared task layout is needed.

### 4. Touch, focus, and accessibility hooks

The shared theme establishes a 44px control target. Activity’s compact 32px visible navigation/overview controls extend their hit area with a transparent pseudo-element; answer-pool rows, repeatable actions, Hint, Regex input, and Sequence row controls use the shared minimum-height token or 44px geometry. Sequence’s drag handle is explicitly 44px wide.

The reviewed markup/runtime includes visible focus treatments and state hooks such as pressed/current/label attributes, live status roles, and announcements where they fit the interaction. Reduced-motion overrides exist for shared transitions and Activity/Sequence state transitions.

This is a source-level accessibility review, not a full screen-reader or assistive-technology test.

### 5. Runtime and generation boundaries

The example set demonstrates a graduated runtime footprint:

- A Term-only Component Mode template and Native Cloze do not require JavaScript. Cloze uses Anki’s native filter.
- Basic Text contains repeatable Definition/Example components. The generator embeds the field-list renderer and interaction runtime and writes an inspectable `javascript.js` bundle. If JavaScript is unavailable, the original field substitution remains visible as delimited source text; per-item list rendering and controls are not initialized.
- Rich Content itself does not parse or transform field contents; Anki handles its own field/media substitutions. The `03-text-rich` example still has JavaScript because its repeatable lists, Hint, and configured user JavaScript require it.
- Hint, Regex Input, Categorize, and Sequence include only the runtime modules they require.
- The generator has no runtime package dependencies; Python package assets are loaded through `importlib.resources`.
- CSS is card-scoped so generated card types can coexist in one Anki note type’s shared Styling field.

This is the actual no-JavaScript boundary: the original Anki field content is not removed, but components whose presentation depends on splitting or interaction fall back to their raw field content rather than their enhanced UI. If the required fallback is more structured than readable source text, that needs a deliberate data/markup design decision; it should not be hidden behind a CSS-only change.

## Owner-confirmed Anki checks already recorded

- Vocabulary Starter / Concept A visual baseline accepted on 2026-12-21.
- Hint reveal behavior confirmed in Anki on 2026-12-22.
- Regex Input and Rich Content confirmed in Anki by the owner (2026-12-22).
- Sequence’s main behavior, order restoration, drag cancellation, User Actions, Night Mode, and narrow-screen appearance have focused owner checks recorded in `docs/STATUS.md`.
- Categorize’s mobile User Actions/result navigation, Night Mode, narrow-screen layout, and exploratory Desktop use have focused owner checks recorded in `docs/STATUS.md`.

The existing testing procedures remain regression references. Do not repeat these manual checks unless the corresponding implementation changes or a concrete defect is reported.

## Limits and non-blocking follow-ups

1. **No independent Anki rendering in this review.** Source inspection cannot replace Anki’s template renderer/WebView. The owner-confirmed checks above remain the evidence for the specific behaviors tested.
2. **No full client matrix.** Not every Anki client/version, especially AnkiDroid User Action behavior, is covered. This is a known platform boundary, not a reason to block unrelated work.
3. **Authored Rich Content is trusted.** The generator wraps the field but does not sanitize arbitrary user HTML or manage media files. This is the documented product contract.
4. **This is not a cross-theme review.** The findings here concern Editorial only. Aubade has since been registered and implemented as the second v4 theme; family-by-family visual acceptance across both themes is tracked in [V4 Family Design Roadmap](V4_FAMILY_DESIGN_ROADMAP.md).
5. **Repeatable-list no-JavaScript presentation.** Basic Text keeps the original Anki field content visible when JavaScript is unavailable, but the delimited source is not transformed into individual list items. This preserves the information, not the enhanced list presentation. Whether that is sufficient for the product’s “readable without JS” requirement is a product-level acceptance question, not a confirmed defect in the current runtime.
6. **No need for a broad refactor.** The CSS and runtime boundaries are already sufficiently explicit for the current component families. Extend only in response to a concrete use case or a demonstrated defect.

## Decision

The integrated source-level review is complete. No immediate production CSS, JavaScript, schema, or dependency change is recommended.

Keep schema v3 and the current component boundaries. Keep Collection frozen for its planned future deactivation; do not remove its implementation or example before an approved replacement/migration decision. This review remains an Editorial-only source review. The next substantive design milestone is family-by-family concept and visual acceptance across the existing Editorial and Aubade themes, starting with Relation; see [V4 Family Design Roadmap](V4_FAMILY_DESIGN_ROADMAP.md).
