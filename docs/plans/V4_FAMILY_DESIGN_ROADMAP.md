# Component Mode v4 — family design roadmap

> **ELI5 —** The v4 engine and both themes already exist. After reviewing and accepting the family concepts in PR #193, production styling is being prepared as one paired Editorial/Aubade batch so the owner can inspect all retained v4 card families in a single Anki review pass.

**Status:** consolidated theme implementation batch in [PR #194](https://github.com/RedHotUnicorn/anki-template-generator/pull/194); owner visual/client QA pending.  
**Themes in scope:** `editorial` and `aubade`.  
**Review batch:** Relation, Reorder, Answer, Reveal, Native Cloze, and Randomized Cloze. Vocabulary / Content remains the accepted reference and is not being redesigned.

## 1. Starting point

The current v4 implementation already has canonical examples and renderers/runtimes for:

- Content / Vocabulary — `01-vocabulary`;
- Relation — `02-relation-select` and `03-relation-many-to-many`;
- Reorder — `04-reorder`;
- Answer / Regex — `05-answer-regex`;
- Reveal — `06-reveal`;
- Native Cloze — `07-native-cloze`;
- Randomized Cloze — `08-randomized-cloze`.

Editorial and Aubade are both registered themes. Both provide CSS for the current v4 feature families. This roadmap is therefore **not** a plan to create a second theme or implement the component engine again. It is a plan to review and complete family-specific compositions in the two existing visual languages.

Vocabulary is the current accepted reference for the shared v4 visual contract. The owner confirmed the combined v4 Vocabulary interaction and visual changes from PRs #183 and #185 in Anki Desktop and AnkiMobile on 2026-12-24. Client/application versions were not recorded.

## 2. Delivery order

### 0. Keep the interaction contract protected — automated coverage added

The two focused automation gaps are covered in [PR #187](https://github.com/RedHotUnicorn/anki-template-generator/pull/187), with Unit tests and Wheel smoke passing:

- [x] Direct v4 `audio.replay` integration coverage, including skipping audio inside hidden Content List items and continuing to a later visible v4 component root.
- [x] Semantic validation for built-in action names and task-scoped targets, while preserving the supported `custom.<name>` namespace.

Native Cloze still delegates output to Anki's native `{{cloze:Field}}` filter and has no discoverable v4 section root. Keep that boundary unless a concrete mixed-composition use case proves that section/audio discovery is needed. Any proposed wrapper must first be tested against Anki's native cloze substitution and card-generation behavior.

### 1. Relation — first design checkpoint

**Canonical examples:** `02-relation-select` and `03-relation-many-to-many`.

The first paired Editorial/Aubade concept is available in [PR #188](https://github.com/RedHotUnicorn/anki-template-generator/pull/188). It covers Select, Many-to-many Overview, and Back result states. The Select sidecar's target pool was also corrected so its distractor IDs resolve.

The remaining family concept boards are staged separately: [Reorder, PR #189](https://github.com/RedHotUnicorn/anki-template-generator/pull/189), [Answer, PR #190](https://github.com/RedHotUnicorn/anki-template-generator/pull/190), [Reveal, PR #191](https://github.com/RedHotUnicorn/anki-template-generator/pull/191), and [Cloze, PR #192](https://github.com/RedHotUnicorn/anki-template-generator/pull/192). These are review drafts, not accepted visual specifications. Do not start production CSS edits until the concepts are reviewed and approved.

Cover these views and states:

- **Select Front:** one prompt and its option pool; current focus must be visually distinct from the selected option.
- **Many-to-many Front:** current question, answer-pool assignments, Previous / Next question navigation, and the Overview entry point.
- **Overview:** all questions and their current assignments, with a clear indication that this is a navigation/summary view rather than the editing surface.
- **Back:** question-to-option results, including selected/correct, missed/correct, selected/extra, and neutral/not-selected states. Do not hide names that help the learner understand the result.
- **Input states:** untouched, focused, selected, disabled/boundary, partially correct, fully correct, incorrect, and unanswered where applicable.

The design must preserve the existing one-source Select and multi-source relation semantics. Do not turn Relation into a generic card grid, and do not borrow Reorder's row-movement language.

**Deliverable:** one approved concept set for both Relation examples in both themes, with Front, Overview where applicable, Back, and the state distinctions above.

### 2. Reorder

**Canonical example:** `04-reorder`.

Show the task as an ordering activity, not as a selection list:

- Front: shuffled rows, a distinct drag grip, current row focus, and the difference between focusing a row and moving it.
- Interaction: pressed/dragging row, insertion target, boundary behavior, and keyboard/controller operation.
- Back: submitted versus canonical position, correct/incorrect positions, and a readable long-list layout.
- Mobile: preserve the grip's touch target and allow the text area to remain a normal scrolling surface.

Keep the existing numeric canonical ordering and stable row identity. Do not share Relation's selected-option presentation.

**Deliverable:** accepted Front/Back concepts for both themes, followed by targeted CSS refinements and visual checks.

### 3. Answer

**Canonical example:** `05-answer-regex`.

Review the learning sequence rather than treating this as a generic form:

- Front: prompt first, quiet answer input, optional in-field placeholder, and no visible caption unless configured.
- Input: empty, focused, typed, and long-answer states.
- Back: restored prompt, expected answer, and correct/incorrect/invalid-pattern feedback.
- Confirm that labels remain optional and that the placeholder is not mistaken for the answer or a visible field title.

Keep the current pairing and validation behavior. A concept must not imply a submit button or a second answer input.

**Deliverable:** accepted Front/input/Back composition in Editorial and Aubade.

### 4. Reveal

**Canonical example:** `06-reveal`.

Show the progressive learning rhythm:

- initial prompt/placeholder;
- one or more revealed steps with a quiet progress indicator;
- previous/next navigation;
- `stop` terminal state and `cycle` progression;
- long hint text and the point at which the action becomes disabled.

Keep revealed content readable and controls secondary. Do not make Reveal look like a graded Answer task.

**Deliverable:** accepted progressive and terminal-state concepts in both themes.

### 5. Cloze

**Canonical examples:** `07-native-cloze` and `08-randomized-cloze`.

Review the two forms together for visual consistency while keeping the implementation distinction explicit:

- Native Cloze continues to use Anki's native filter.
- Randomized Cloze keeps its own selection/restoration behavior.
- Cloze emphasis should be clear without surrounding every deletion with a heavy badge or panel.
- Check surrounding sentence context, punctuation, multiple deletions, and long text.
- Light/Night contrast and narrow-width wrapping must remain readable.

**Deliverable:** accepted Cloze emphasis and context treatment for both themes, without changing native rendering semantics as a visual shortcut.

## 3. Shared acceptance criteria

Every family goes through the same review loop:

1. **Inspect current output first.** Start from the canonical example and generated markup/CSS. Record concrete issues instead of assuming that every existing style needs replacement.
2. **Prepare the concept.** Use the same content and comparable states for Editorial and Aubade. Include Front and Back; include Overview or intermediate states when the task has them.
3. **Review the concept before implementation.** Separate shared semantic rules from each theme's visual expression. Do not force one family to copy another family's layout.
4. **Implement narrowly.** Change the relevant theme CSS and focused tests only. Do not change schema, renderers, runtime, CLI behavior, or dependencies unless a concrete behavior defect requires a separate scoped change.
5. **Protect the accepted layout.** Add Theme Preview coverage and commit screenshot baselines only after the actual generated layout has been reviewed. Cover both themes, phone/desktop, and Light/Night when the preview scenario supports them.
6. **Verify in Anki.** For changes that affect actual rendering or interaction, the owner checks the relevant generated card in Anki Desktop and AnkiMobile. Record versions when available; do not imply that one check establishes the entire client matrix.

The shared design contract must continue to distinguish:

| State | What it means | It must not be confused with |
|---|---|---|
| Active section | The component currently being operated/reviewed | Focus or selection |
| Keyboard/controller focus | The exact control receiving input | A selected answer/row |
| Selected | A learner-chosen option or row state | Current focus |
| Disabled | An action is unavailable | A low-emphasis but actionable control |
| Result | The evaluated correctness/state of an answer | Selection or focus |

Retain 44px practical touch targets where the component allows, visible focus that does not rely on color alone, reduced-motion support, readable Light/Night contrast, and a no-hover path. Test long labels, long content, first/last boundaries, and narrow layouts when relevant.

## 4. Visual Preview limitations

Theme Preview is a Chromium rendering/regression aid, not Anki's template engine. Its current document builder does not execute the interaction runtime to produce real user-driven state transitions. Therefore:

- use screenshot baselines for generated default/static layouts and for explicitly prepared state-attribute scenarios;
- use CSS/Node tests for the relevant state hooks and runtime behavior;
- use Anki for the final client-side interaction check;
- never treat a screenshot of a manually forced state attribute as proof that the runtime reaches that state correctly.

The committed screenshot baselines currently protect Vocabulary Front/Back in both themes, phone/desktop, and Light/Night. Extend them family by family after visual acceptance; do not refresh baselines merely to make a failing diff green.

## 5. Scope guardrails

- Do not redesign the accepted Vocabulary composition while working on other families.
- Do not revive Collection as an active design target. It remains frozen v3 legacy scope pending a separately approved migration/deactivation decision.
- Keep Relation and Reorder separate task models with their own focus, selection, movement, and result semantics.
- Do not introduce a universal Activity Engine, a generic layout DSL, more theme IDs, or a theme plugin API.
- Keep new feature ideas (TTS, Native Type Answer, media packaging, RTL, and Browser Appearance) in the deferred backlog until a concrete use case changes priority.
- For the initial consolidated review, keep the already-approved family concepts together in one paired-theme production batch so the owner can test all retained v4 cards at once. After that review, scope follow-up corrections to the affected family or shared contract. A concept-only PR may contain SVG/Markdown; a production styling PR must identify themes, states, tests, and the Anki checks it affects.

## 6. Next immediate task

Run the **consolidated owner review** from PR #194. Inspect paired Editorial/Aubade previews for Relation, Reorder, Answer, Reveal, Native Cloze, and Randomized Cloze across Front/Back, Light/Night, Desktop/Phone. Record the owner's feedback before making visual follow-up changes. Do not mark the batch fully accepted until the relevant cards have been checked in Anki Desktop and AnkiMobile.
