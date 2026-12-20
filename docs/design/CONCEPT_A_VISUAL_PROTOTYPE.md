# Concept A — visual prototype 02

**Status:** revised static design proposal for owner review; not production CSS or a renderer contract.  
**Related:** [Original three-concept review](VOCABULARY_CONCEPT_REVIEW.md), [Composition specification](CONCEPT_A_COMPOSITION_SPEC.md), [Visual Redesign plan](../plans/VISUAL_REDESIGN.md).

## Purpose

This is a restrained refinement of the original **A — Lexicographic Entry** mockup. The original information architecture and overall proportions are the reference; this pass is not a new interpretation of the concept.

- [Open the revised Front / Back prototype](assets/concept-a-front-back.svg)
- [Open the content and narrow-screen stress cases](assets/concept-a-stress-cases.svg)
- [Open the sentence-length Term mockup](assets/concept-a-long-term.svg)

## What is preserved from the original

- The same side-by-side Front and Back composition and comparable card proportions.
- The quiet metadata strip and prominent Front headword.
- A compact Back identity anchor, followed immediately by **Meaning** as the primary answer.
- **In Context** as the next reading section, with the example and its audio affordance kept together.
- Existing section-level navigation affordances (‹ 1 / 3 ›) and the **Show more** affordance for the memory cue.
- The active-section marker as a functional cue beside the context section.
- Memory Cue and Additional Material remain supporting continuation, not separate nested cards.

## What this pass refines

- Removes the redundant second metadata line under the Back headword.
- Tightens the typographic roles: the headword is an identity anchor on Back; Meaning is the main answer; example prose is clearly readable but secondary.
- Uses one restrained semantic accent for the active/answer cues.
- Keeps surfaces flat and separators fine; no drop shadows, nested panels, or decorative badges.
- Keeps controls next to the sections they operate on.

## Stress cases

The companion sheet checks the same composition against:
- sparse metadata and a long German compound;
- independent Definition and Example lists with different item counts;
- a long, wrapping example;
- a narrow-screen layout hypothesis.

The separate sentence-length Term study checks a different case: **Term contains a complete, multi-clause sentence rather than a word or short phrase**. It uses a prose-scale size on the Front and a compact identity treatment on the Back. The complete sentence remains visible, wraps naturally, and does not become an oversized headline or get truncated.

This is a visual direction, not yet a rule for automatic font scaling or a proposal for a new schema option. The mockup does not decide whether production should select this treatment by content type, configuration, or another mechanism.

These are still static design studies. In particular, the narrow-screen view is a proposal, not verified production behavior or a chosen breakpoint.

## What this is not claiming

The SVGs do not specify production CSS, exact responsive behavior, Anki's native audio control appearance, all empty states, or every repeatable-list state. Example text and metadata are illustrative. Definition and Example remain independent lists; their navigation counters do not imply pairing.

## Review criteria

Please judge this against the original Concept A, not against a generic preference for novelty:

1. Does it retain the original compact dictionary-entry character?
2. Is Meaning still the first and unmistakable answer on Back?
3. Does In Context read as evidence directly following the meaning, rather than as another card?
4. Are the familiar section controls and active-section cue retained without becoming decorative clutter?
5. Does the same hierarchy survive sparse metadata, long content, a narrow screen, and a sentence-length Term?
6. Can a sentence-length Term remain complete and readable without dominating the entire card?
7. Does the revised typography improve hierarchy without changing the concept?

A positive review would approve this composition for one contained Anki prototype. It would not approve production CSS or schema changes by itself.
