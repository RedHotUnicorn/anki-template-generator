# Vocabulary Back — theme concepts and interaction states

These concepts use the same content and mobile artboard so the visual languages can be compared directly. The active section is **In Context** in both drawings.

## Shared content hierarchy

1. Term — stable lexical anchor.
2. Meaning — the primary answer and strongest reading element.
3. In context — one example at a time, with quiet step navigation.
4. Memory cue — secondary supporting information.

The examples are illustrative content, not a new component or a new template contract.

## Editorial — open lexicographic page

- Warm paper surface and controlled whitespace.
- Serif typography carries the vocabulary and reading content.
- Meaning is the strongest element after the term.
- Labels are small, muted and lightly tracked; they should orient, not compete.
- Sections are separated by a single hairline. No nested cards or decorative list bullets.
- Example navigation is inline and quiet.
- The active section gets a barely-there paper tint and a slightly stronger label. It must still read as one continuous page.
- The whole page should feel like a compact dictionary entry, not a dashboard.

## Aubade — precise reading instrument

- Gunmetal-inspired neutral surface, dark ink and a restrained warm accent.
- Square geometry and strict alignment; mono labels provide instrumentation.
- Body content stays open and readable in a humanist sans-serif.
- Structural emphasis comes from a clear outer boundary and selective separators, not a box around every field.
- The active section is identified by a compact accent signal in its index/label and a restrained surface shift. No full orange panel and no extra box.
- Hard offset depth is reserved for one primary action. Secondary navigation remains plain.
- The accent is a signal, not a large background fill.

## Interaction-state contract

The visual system must distinguish these states; they are not interchangeable:

| State | Meaning | Editorial | Aubade |
|---|---|---|---|
| Default | Available, not currently operated | Normal page typography and hairline structure | Normal geometry and neutral borders |
| Active section | Section currently being operated/reviewed | Subtle paper tint plus stronger section label; no vertical bar | Small warm index/label signal plus restrained surface shift |
| Keyboard focus | Exact control receiving keyboard/controller input | Clear, high-contrast outline with offset; never rely on color alone | Crisp square outline with offset; never rely on shadow alone |
| Selected item | Chosen option/value in a set | Quiet filled mark or underline, distinct from section tint | Solid/high-contrast selection marker or surface, distinct from active-section signal |
| Disabled | Temporarily unavailable | Muted text and controls; no misleading emphasis | Reduced contrast and no tactile shadow; retain legible text |

### Apply the states to existing component families

- **Content:** active section may be Meaning, In Context or Memory Cue. Focus belongs to the actual step/navigation/show-more control. A section is not “selected” just because it is active.
- **Relation:** active section/prompt context is separate from the focused option. A chosen option has the selected treatment; keyboard focus remains independently visible.
- **Reorder:** the active task area is separate from the focused row/handle. A row being moved or chosen gets the selected treatment; focus stays on the operated control.
- **Answer:** the answer area can be active, while the text input independently shows focus. Submitted/correctness feedback is a result state, not selection or focus.
- **Reveal:** the current reveal section is active; the Reveal button can receive focus. Revealed content is a visibility/result state, not a selected item.
- **Cloze:** the current prompt/context can be active; the actual cloze input/control receives focus. A chosen answer or evaluated result must not reuse the active-section styling.

### Non-negotiable interaction rules

- `:focus-visible` must remain obvious for keyboard and 8BitDo Micro navigation.
- Focus indicators must not depend on hover, animation, or color alone.
- Selected and active states must remain distinguishable in light and night modes.
- Disabled controls must remain readable and must not look actionable.
- Respect reduced motion and no-hover interaction.
- Map this contract onto existing markup/classes. Do not add components, change schemas, or invent runtime state solely to satisfy the drawings.

## Guardrails before CSS implementation

- Keep the existing components, markup contracts and feature IDs.
- Suppress decorative list markers only in the relevant Content presentation; preserve semantic list markup and meaningful ordering.
- Do not change shared base CSS or legacy v3 output.
- Compare both themes with the same fixtures at phone and desktop sizes.
- Add preview assertions for unwanted markers, internal scrolling, overflow and state hooks where those hooks already exist; use screenshot review for visual quality because geometry tests alone cannot judge taste.
- Do not claim Anki rendering/manual QA from browser preview checks.
