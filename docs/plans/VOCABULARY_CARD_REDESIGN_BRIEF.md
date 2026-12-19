# Vocabulary Card Redesign — Updated Task Brief

**Status:** Research brief approved for concept exploration; no production design approved.  
**Date:** 2026-12-19  
**Scope:** Vocabulary Starter Front and Back, with immediate emphasis on Back information architecture.

## 1. Product question

Design a vocabulary review card that makes the learner's retrieval attempt and the feedback after reveal feel clear, trustworthy and intentional. The goal is not to decorate the current component stack. The goal is to organise lexical information according to its learning role.

The Back should answer, in a fraction of a second:

- What was the meaning I was trying to recall?
- How is this word actually used?
- What additional information is worth retaining for this word?

The result must feel like a mature language-learning/reference product, not a dashboard, generic UI kit, or a stack of styled component cards.

## 2. Current product and implementation context

## 2A. Architectural balance: configurable structure, reusable rendering

A specific visual composition is not permission to hardcode a vocabulary-specific card renderer. Equally, flexibility is not a reason to expose every CSS decision as a JSON option.

Use four distinct responsibilities:

1. **Note data** — the user's Anki fields contain values: headword, part of speech, gender, CEFR level, gloss, definition, examples, mnemonic and media. These are sample values, not constants in the renderer.
2. **Template composition (`template.json`)** — maps fields to generic components, determines Front/Back order, and places metadata in generic metadata positions. It describes *what information is present and where it belongs*, not pixel values.
3. **Theme/design system** — supplies the visual defaults for semantic roles: identity/metadata, primary answer, usage context, and supporting material. It owns typography, spacing, surfaces, responsive behaviour, Light/Night Mode and control styling.
4. **Per-note `local_config` (`CardConfig`)** — provides narrowly scoped overrides for a note when a real exception is needed. It must not become a second full template language or a way to redefine the overall card layout per note.

### Existing architecture that should be reused

- Component Mode already makes Front and Back independent ordered arrays of generic registered components.
- Header is already a separate configurable structure. Its `items` can reference Anki fields or fixed text and assign a position. Therefore a display such as “noun · feminine · B1” is sample content in a configurable metadata region, not a hardcoded vocabulary-specific heading.
- If a note has separate fields for part of speech, gender and CEFR, the header can reference those fields independently. If the note stores part of speech and gender together, it can reference that combined field instead.
- The Editorial theme should style those generic positions and component roles without knowing the Anki field names `POS`, `Gender`, or `CEFR`.

### Scope of local configuration

The current `local_config` / `CardConfig` is an opt-in per-note override mechanism. Today it supports limited field-level settings (such as list separators, label visibility and Term size) and component behaviour (such as collection selection/order). It does not redefine the template's Front/Back composition or move metadata around.

Preserve that distinction:
- Put stable structure and metadata-to-field mapping in the note type's `template.json`.
- Put note-specific values in ordinary Anki fields.
- Use `CardConfig` only for supported per-note exceptions, not routine composition.
- Do not require every note to repeat the same metadata/layout JSON.
- Do not expose CSS properties, coordinates, margins, colours or arbitrary typography values in note data.

### Minimum viable flexibility

Start with the capabilities already present: generic Header field references, independently ordered component arrays, reusable component renderers, and theme-level role styling.

Only introduce a generic layout/grouping primitive if the selected concept genuinely requires a relationship that the current arrays and Header cannot express. If needed, prefer a small reusable primitive with a semantic purpose (for example, grouping primary answer content) over a hardcoded `lexicographic_entry` component or a large nested layout DSL. Prove the need in a concept first; do not add schema options speculatively.

**Design acceptance criterion:** replacing the fields `POS`, `Gender`, and `CEFR` with unrelated metadata fields, or omitting any one of them, must not require changing component renderers or production CSS. The template configuration supplies the mapping; the theme supplies the presentation.



The generator creates Anki templates from user-supplied fields and reusable components. It is not a deck generator and does not analyse a user's vocabulary automatically.

Vocabulary Starter currently uses:

- Term
- Hint
- Definition List
- Example List
- Mnemonic
- Rich Content (HTML, image, audio and other user-provided media)
- Header metadata such as POS and CEFR

Definition and Example are separate repeatable fields/components. Their items are not guaranteed to map 1:1. The design must not visually imply a sense-to-example pairing that the data does not express.

Existing behaviour to preserve:

- independent Front and Back component ordering;
- progressive Hint behaviour and its adaptive rendering;
- definition/example stepping and list expansion;
- audio replay behaviour and Anki-native sound controls;
- active-section indicator on both Front and Back;
- existing User Action slots:
  - 1 — audio replay
  - 2 — previous card section
  - 3 — next card section
  - 4 — previous item / collapse in active list
  - 5 — next item / expand in active list
  - 6 — Diagnostics
- keyboard mappings already configured by the template;
- mobile 44px minimum touch targets;
- Light/Night Mode, reduced motion and responsive layouts.

Do not change these mappings or interactions as part of the concept work.

## 2B. Composition model: keep the current flat sequence unless a concrete design proves otherwise

The current ordered Front/Back component arrays are a useful, intentionally simple composition model. They express component presence and reading order without introducing a general-purpose layout language.

A flat sequence does have limits: it cannot explicitly encode semantic grouping, parent/child relationships, shared layout regions, or relationships between components beyond order. However, those limits do not by themselves justify nested configuration. A theme may visually group adjacent components, and the Header already provides a separate metadata region.

Adopt the following decision rule:

- Keep the flat ordered component arrays as the default composition model.
- Do not introduce nested groups, containers, slots, grids, or a general layout DSL just to reproduce one concept.
- First test whether the approved design can be expressed with the current Header, component arrays, component options, and theme-level CSS.
- If a concrete, reusable relationship cannot be expressed cleanly, document that exact use case and compare the smallest generic extension against a theme-only solution.
- Any extension must have clear semantics, predictable empty-state behaviour, bounded nesting (preferably none initially), and a migration story. Avoid vocabulary-specific structures such as `lexicographic_entry`.

The architectural goal is not maximum configurability. It is the smallest stable configuration model that can express materially different card structures without forcing users to manage presentation details.

## 2C. Visual prominence: a second axis independent of order

Explore a small semantic **visual prominence** scale. Do not call it importance in the implementation: semantic importance, reading order, and visual emphasis are related but distinct.

- **Order** determines the sequence in which information is encountered.
- **Prominence** determines how strongly an element attracts attention within that sequence.
- **Component role** provides sensible defaults (for example, identity metadata, primary answer, definition, usage context, supporting material).
- **Theme** translates semantic prominence into actual typography, contrast, spacing, and surface treatment.

A preliminary four-level vocabulary for design exploration:

| Level | Intended role |
|---|---|
| `prominent` | Primary focal content |
| `normal` | Main readable content |
| `subtle` | Supporting content |
| `quiet` | Low-attention metadata or auxiliary detail |

These are semantic levels, not fixed font sizes or CSS recipes. Their visual implementation belongs to the theme and must adapt to Light/Night Mode, screen width, and component type. A `quiet` label must still remain legible and accessible; prominence must not be used to hide information.

### Defaults and configurability

- Prefer defaults derived from component/semantic role and theme, so users do not have to annotate every component.
- If a component's role varies by context, consider a small optional template-level prominence override only after a real use case demonstrates the need.
- Do not put prominence settings in per-note `CardConfig` by default; it describes template composition, not individual note content.
- Do not expose raw CSS values, arbitrary scales, or a 1–10 numeric score.
- Do not infer that later items are always less important. Position and prominence must remain independent.
- Validate the scale with contrasting cases: a prominent Term on Front, a primary answer on Back, quiet grammar metadata, an important long example, and a mnemonic that is essential for one note but optional for another.

The scale is a design hypothesis, not an approved schema field or API. First test whether component-role defaults and the theme can achieve the intended hierarchy without new JSON. Add a configuration override only if users need a repeatable, meaningful choice that cannot be handled by good defaults.

## 3. What we learned from the failed A/B experiment

The previous Editorial Dictionary and Study Sheet concepts were not sufficiently different. They changed component surfaces while keeping the same information order and visual hierarchy. The result looked cleaner but did not solve the feeling that Back was unfinished.

Do not iterate on those two concepts. They are rejected as design foundations, although selected details may be reusable.

The next concepts must change the information architecture and reading flow, not simply:
- add/remove a surface;
- change a border or background;
- compare serif and sans;
- alter a few spacing values.

## 4. Evidence-aware design principles

Use these as constraints, not as claims that a particular UI is scientifically proven.

1. **Retrieval before reveal.** Preserve a clear Front that asks the learner to recall rather than exposing the answer prematurely. Back is the feedback state; the core answer must be easy to identify.
2. **Meaning is the primary feedback.** If a concise translation/gloss exists, it is a candidate for primary answer. If not, the learner-facing definition takes that role. This ordering remains an open decision when both exist.
3. **Context matters.** Examples should be informative and natural. Emphasise the target word within its sentence. Keep associated audio adjacent to the sentence it plays.
4. **Do not fabricate relationships.** Definitions and Examples are currently independent lists; do not present them as paired senses without a model change.
5. **Keep mnemonic material proportional.** Do not make it the visual centre by default. Do not hide all mnemonic/Rich Content automatically: user-provided material may be essential for a particular note.
6. **Remove extraneous visual work.** Typography, grouping, proximity and whitespace should do most of the work. Surfaces, lines and colors require a clear semantic or state purpose.
7. **Fast feedback, optional depth.** Do not add clicks before the learner can verify the answer. Progressive disclosure is allowed for supplementary material, not as a substitute for core feedback.
8. **Functional focus stays visible.** Active-section marker and repeatable-list controls are part of navigation semantics, not decoration.
9. **Content-aware composition.** Design for short terms, long German compounds, short glosses, multiline definitions, variable examples and optional media.
10. **Cross-platform by default.** Avoid hover-only states and assume Anki WebView constraints; test desktop, narrow phone, Night Mode and native audio.

## 5. Three concept directions to explore

Create three materially different concepts. These are starting directions, not final approved solutions.

### Concept A — Lexicographic Entry (current preferred direction)

The owner prefers this visual direction, subject to the architecture and configurability requirements in section 2A. This is a preferred design hypothesis, not approval of a hardcoded implementation.

A compressed learner-dictionary entry.

- Meaning/gloss is the primary answer.
- Headword and metadata form a compact identity region. The visual region is generic; POS, gender, CEFR or other metadata values are supplied through configured Anki field references, never hardcoded into renderers.
- Definition provides precision.
- Example sentences follow as evidence of use, with the target word emphasised.
- Pronunciation/audio stays next to the relevant word or sentence.
- Additional material sits below the lexical core and uses progressive disclosure only when appropriate.

This direction borrows information hierarchy from OALD/Cambridge, and typography/restraint from Ankite.

### Concept B — Context in Use

An example-led learning record.

- The Back reveals a high-quality, natural sentence as the main visual object.
- The target word is unmistakably highlighted within that sentence.
- Sentence audio is directly adjacent.
- Meaning/translation appears as a concise interpretation of the use, followed by definition details where available.
- Other independent examples remain a list; do not fabricate pairings with definitions.

This direction explores the idea that word knowledge is not only a translation but the ability to recognise and use the word in context. It must still provide immediate answer feedback; the example cannot obscure the meaning.

### Concept C — Lexical Study Record

A compact, structured reference record rather than a flowing article.

- The headword and grammar metadata are arranged as a compact identity block.
- The meaning is a clear answer field.
- Supporting lexical facts (definition, forms, usage examples, audio, mnemonic and rich media) are arranged as clearly differentiated reference rows/regions.
- The layout uses consistent typographic labels and alignment instead of a collection of separate cards.
- On desktop it may use a controlled two-column relationship; on mobile it must reflow into one clear reading sequence.

This direction tests whether an information-dense but orderly study record is more complete and trustworthy than an open editorial page.

Each concept must show both Front and Back, use the same test data, and have a distinctly different hierarchy and composition. Do not create three color/font variants of the same wireframe.

## 6. Design research and deliverables

### Phase 1 — Research record (this brief is accompanied by docs/research/VOCABULARY_CARD_DESIGN_RESEARCH.md)

Maintain a list of real references with:
- source and direct URL;
- screenshot/preview URL where available;
- inspection status (live page, image, README only, inaccessible);
- pattern worth adapting;
- what not to copy;
- platform/data limitations.

Keep research findings separate from visual preference and design hypotheses.

### Phase 2 — Concept artefacts before code

Create three complete Front/Back visual mockups using the same representative note data. Initial static artefacts and the review guide are in [docs/design/VOCABULARY_CONCEPT_REVIEW.md](../design/VOCABULARY_CONCEPT_REVIEW.md).

Required content stress cases:
- ordinary short vocabulary term;
- long German compound word;
- concise meaning/gloss;
- multi-line definition;
- multiple independent definitions and examples;
- example with the target word highlighted;
- example audio and Anki-native audio;
- mnemonic with one and multiple entries;
- optional Rich Content with text, image and media;
- empty optional fields.

At this stage, mockups are visual design artefacts, not production HTML/CSS and not a change to the generator.

The owner should be able to compare the three directions in one glance without installing anything in Anki or running a new test pipeline.

### Phase 3 — Choose and stress-test a direction

Review:
- clarity of the answer after reveal;
- relationship between meaning and use;
- distinction between essential and optional information;
- target-word prominence in context;
- perceived completeness/trustworthiness;
- layout under short/long content;
- mobile and Night Mode plausibility.

If none is persuasive, revise the information architecture rather than polishing the same layout.

### Phase 4 — Translate the approved direction to the generator

Only after a concept is selected:
- map its hierarchy to existing components first;
- identify any genuine data-model limitation;
- propose schema/runtime changes separately and justify them;
- build a single contained test card type beside the existing test type;
- use the existing generation workflow and output path;
- append one clearly named experimental CSS file to the generated combined stylesheet if required;
- leave the production Editorial theme unchanged until owner acceptance.

Do not require the owner to create another Note Type, duplicate fields, or find files in temporary folders. Avoid a manual test setup that takes more time than the design decision is worth.

## 7. Explicit non-goals

- No production CSS implementation before concept selection.
- No changes to User Action mappings or runtime interaction semantics.
- No generic redesign of Categorize, Sequence or Collection during this vocabulary-card task.
- No new note schema solely to make a mockup look more elegant.
- No assumption that one note with many senses is always better than multiple atomic cards.
- No typography bake-off.
- No generic dashboard aesthetic, nested-card stack, decorative colored rails or unexplained iconography.

## 8. Acceptance criteria

The concept phase is complete when:

1. The reference/research index is committed and distinguishes inspected from uninspected sources.
2. Research claims are linked and their transfer limits are stated.
3. Three genuinely different Front/Back concepts are rendered with identical content.
4. Each concept has a clear learning rationale and documented trade-offs.
5. The owner can compare concepts without changing Anki or the project's test pipeline.
6. No production code is changed until a direction is selected.
