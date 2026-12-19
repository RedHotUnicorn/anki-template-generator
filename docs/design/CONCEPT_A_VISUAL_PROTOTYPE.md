# Concept A — visual prototype 01

**Status:** static design proposal for owner review; not production CSS or a renderer contract.  
**Related:** [Composition specification](CONCEPT_A_COMPOSITION_SPEC.md), [Visual Redesign plan](../plans/VISUAL_REDESIGN.md).

## Purpose

This prototype turns the approved direction of Concept A — Lexicographic Entry — into a more complete Front/Back visual composition. It is intentionally built as a static SVG so the information hierarchy can be reviewed before implementation details influence the design.

It uses generic example fields and the existing conceptual component order. It does not introduce a vocabulary-specific renderer, new component, nested layout model, schema option, or new interaction.

[Open the Front / Back prototype](assets/concept-a-front-back.svg)

## Design decisions

### Front — retrieval first

- Metadata is compact and quiet, separated from the main prompt by whitespace rather than a panel.
- The Term is the unmistakable focal point. It uses a restrained display treatment, not bold weight alone.
- Gender is represented in the metadata, not repeated as an ornamental badge around the Term.
- Hint is visually recognizable as an available interaction, but it does not compete with the prompt or reveal the answer.

### Back — answer, then evidence

- The repeated Term acts as an identity anchor, not a second hero heading.
- Definition is the first and clearest answer. Its hierarchy comes from placement, type, and a restrained semantic cue rather than a large nested card.
- Examples are set as readable prose. The target word is emphasized in context; the audio affordance stays beside the example it belongs to.
- Definition and Examples remain independent lists. Their numbering is local and does not imply one-to-one pairing.
- Mnemonic is visibly a memory aid, but quieter than the lexical answer.
- Optional rich content is represented as a simple continuation region, not another card inside a card.

### Overall visual language

- One calm reading canvas, with only a few deliberate separators and surfaces.
- Start-aligned prose and comfortable measure; the short target term can use a display treatment.
- Controls sit next to the content they operate on.
- Color communicates semantic role or state; it is not used as decoration.
- The composition is designed to reflow into one column on narrow screens. The SVG is a comparison board, not a responsive implementation.

## Deliberate omissions

The prototype does not attempt to demonstrate every component or state. In particular, it does not settle:
- exact production typeface or font loading;
- exact token values, spacing scale, or responsive breakpoints;
- every Header empty-state behavior;
- all repeatable-list stepping / expansion states;
- native Anki audio rendering;
- all media and Rich Content variants;
- Light/Night Mode parity.

Those belong to implementation and focused Anki validation after the composition is accepted.

## Review criteria

Review the hierarchy and reading flow, not tiny style details:

1. On the Front, is the prompt clearly the main event without making the metadata or Hint feel disconnected?
2. On the Back, is the answer immediately identifiable, with examples clearly supporting rather than competing with it?
3. Does the page feel like one composed reading interface rather than a stack of nested cards?
4. Is the mnemonic distinct enough to recognize without stealing attention?
5. Does the amount of whitespace feel intentional rather than wasteful?
6. Is there any content region that should move, disappear, or change its relative emphasis?

A positive review approves the direction for one contained Anki prototype. It does not approve production CSS or schema changes by itself.
