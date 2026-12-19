# Vocabulary Starter — Three Concept Review

These are **static design artefacts**, not Anki templates. Open each SVG directly in GitHub or view the embedded previews below. No installation, generation or Anki setup is needed to compare the directions.

All three concepts use the same headword, metadata, hint, first definition, first example, audio affordance and memory cue. Only the information hierarchy and composition change.

## A — Lexicographic Entry

Meaning is the first answer. The headword is a compact identity anchor; the definition is the primary feedback. The example follows as usage evidence. The overall flow is an abbreviated learner-dictionary entry.

![Concept A — Lexicographic Entry](VOCABULARY_CONCEPT_A_LEXICOGRAPHIC_ENTRY.svg)

**What it is testing**
- Does a dictionary-like reading order make the Back immediately understandable?
- Does the answer feel important without another oversized Term?
- Can an example sit close to the answer without pretending to be paired to a particular definition?

**Trade-off:** the most conventional and scannable option, but it may feel less distinctive if the typographic hierarchy is too quiet.

## B — Context in Use

The example sentence becomes the main visual object. The target word is highlighted in its actual sentence, and its audio is adjacent. Meaning remains explicit and independently navigable below.

![Concept B — Context in Use](VOCABULARY_CONCEPT_B_CONTEXT_IN_USE.svg)

**What it is testing**
- Does seeing the word in a meaningful sentence make the card feel more like language and less like a glossary?
- Does target-word emphasis help connect the headword to real usage?
- Can the meaning remain easy to find even when context leads?

**Trade-off:** the most vivid usage-oriented option, but the example may compete with the answer if it becomes too dominant. It should not be used when the example is weak, overly long, or uninformative.

## C — Lexical Study Record

The Back is organised as a compact reference record: stable left-side labels, right-side values, and fine separators. It relies on alignment and consistent rows rather than separate cards.

![Concept C — Lexical Study Record](VOCABULARY_CONCEPT_C_LEXICAL_STUDY_RECORD.svg)

**What it is testing**
- Does a structured record feel more complete and trustworthy?
- Can the learner scan meaning, usage, memory cue and media as clearly differentiated kinds of information?
- Does a label/value grid remain usable at narrow mobile widths?

**Trade-off:** the most information-dense and system-like option. If the label rail becomes too wide or repetitive, it may feel like a form rather than a learning card. On narrow screens, labels may need to move above values.

## Shared constraints visible in all three

- Front is held constant to keep the comparison focused on Back.
- Controls (‹ 1 / 3 › and Show more) stay in the same row as their section heading and are visually secondary.
- The active-section marker appears only as a functional navigation state, not as a permanent decorative rail.
- Definition and Example lists remain independent. The mockups do not imply that Definition 1 belongs to Example 1.
- Audio is placed next to the content it plays.
- Mnemonic and Rich Content are supporting information, but they are not automatically discarded or hidden.
- These mockups are not final responsive proofs. Narrow-screen and Night Mode stress cases follow after a direction is selected.

## Configuration note

The text shown in the identity line (for example, `Substantiv · feminin` and `B1`) is example data, not a hardcoded part of Concept A. The composition reserves a generic metadata region. The note type's `template.json` maps whichever Anki fields the user has to that region using the existing Header field references. A different note type can put other metadata there or omit it without changing the renderer.

The theme owns the treatment of the metadata region. `CardConfig` remains a narrow, optional per-note override mechanism; it is not used to restate the layout or repeat the same metadata mapping on every note.

## The actual decision

Do not choose the most visually unusual option. Choose the one that best answers these questions:

1. Can I verify the meaning immediately after revealing the card?
2. Do I understand how this word is used?
3. Does the example reinforce the word without stealing attention from the answer?
4. Does the card feel complete without making every field look like a separate component?
5. Does the structure still work when content length and optional fields change?

### Recommended review sequence

1. Compare A, B and C at full size.
2. Pick the strongest information architecture, not the exact font size or line colour.
3. Identify anything that should be borrowed from another concept.
4. Only then create content stress cases and translate the approved structure into Anki components.
