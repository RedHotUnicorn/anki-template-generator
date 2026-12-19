# Concept A — configurable composition specification

**Status:** owner-review artifact; design hypothesis, not a production schema or renderer specification.  
**Base:** Visual Redesign / Vocabulary Card Redesign brief, merged in PR #97.

## Purpose

Turn **A — Lexicographic Entry** into a concrete, data-driven composition and test whether the existing Header, ordered component arrays, component options, and Editorial theme can express it.

This document deliberately does not propose a new component, schema field, grouping primitive, CSS API, or runtime change.

## 1. Composition at a glance

### Front — retrieval prompt

1. **Metadata strip** — optional identity/context metadata, compact and quiet.
2. **Term** — the focal prompt; prominent, with content-aware sizing.
3. **Hint** — progressive reveal, visually distinct as an interaction rather than a decorative badge.

The Front should remain sparse. It must not reveal the answer/definition by default.

### Back — answer and evidence

1. **Metadata strip** — same configurable metadata mapping as Front.
2. **Term** — repeated identity anchor, smaller than the Front focal term.
3. **Definition / meaning** — the primary answer and first feedback target.
4. **Examples / usage** — independent examples, presented as readable prose; target word emphasis and associated native audio stay with the example.
5. **Mnemonic** — supporting memory aid, quiet by default but not hidden.
6. **Rich Content** — optional user-authored media or additional explanation, after the lexical core.

The sequence is a reading order, not a ranking. An important example or mnemonic may deserve more attention than its position suggests; role defaults should not prevent that.

## 2. Generic metadata mapping

Metadata is a configurable region, not a vocabulary-specific renderer.

A representative mapping when the note type has separate fields:

| Header position | Field reference | Example value | Semantic role |
|---|---|---|---|
| left | POS | Substantiv | quiet metadata |
| center | Gender | feminin | quiet metadata |
| right | CEFR | B1 | quiet metadata |

If the note type instead stores POS and gender together, the center/left mapping can point to that combined field. A different note type can map unrelated metadata fields into the same positions. The theme knows only the positions and their metadata role; it must not know field names.

Illustrative Header fragment (field names are examples supplied by the note type):

~~~json
"header": {
  "enabled": true,
  "show_on": ["front", "back"],
  "items": [
    { "type": "field", "field": "POS", "position": "left" },
    { "type": "field", "field": "Gender", "position": "center" },
    { "type": "field", "field": "CEFR", "position": "right", "style": "level" }
  ]
}
~~~

This is a mapping example, not a claim that every metadata arrangement is ideal. Confirm the current Header renderer's behavior when multiple items are empty and whether separators/positions collapse cleanly. If it does not, document that exact gap before considering a generic extension.

**Empty-state expectations:**
- Any one metadata field may be empty without showing a literal placeholder such as “undefined”.
- If all metadata fields are empty, the metadata region should consume no meaningful vertical space.
- If only one field remains, it should not look like a broken three-column table.
- Long metadata values must wrap or truncate according to an intentional, accessible rule; they must not collide on narrow screens.

Do not add fallback labels or sample values in the renderer.

## 3. Illustrative component mapping

The existing flat arrays can describe the information order without adding a vocabulary component:

~~~json
"front": [
  { "type": "term", "field": "Term", "font_size": "large" },
  {
    "type": "hint",
    "field": "Hints",
    "placeholder": "?",
    "behavior": "cycle"
  }
],
"back": [
  { "type": "term", "field": "Term", "font_size": "medium" },
  {
    "type": "definition_list",
    "field": "Definitions",
    "label": "Meaning",
    "show_label": true,
    "display": { "mode": "step" }
  },
  {
    "type": "example_list",
    "field": "Examples",
    "show_label": false,
    "display": { "mode": "step" }
  },
  {
    "type": "mnemonic",
    "field": "Mnemonics",
    "label": "Memory cue",
    "show_label": true
  },
  {
    "type": "rich_content",
    "field": "Extra",
    "label": "Additional material",
    "show_label": true
  }
]
~~~

This is intentionally close to the existing Editorial Design Lab configuration. Exact field names and labels are note-type choices. The fragment must be checked against the current schema/validator before it is treated as an executable example.

### Important data boundary

Definitions and Examples remain independent lists. The composition must not draw connecting lines, create paired rows, or imply that Definition 1 explains Example 1 unless the underlying note data explicitly represents that relationship.

The target word may be emphasized inside an example only when the component's existing content/rendering behavior supports it. Do not invent a new data relationship to achieve the visual effect.

## 4. Prominence defaults to explore

Prominence is a theme-level interpretation of component role, independent of order. The following table is a visual hypothesis, not a schema contract:

| Region / role | Front default | Back default | Why |
|---|---|---|---|
| Metadata | quiet | quiet | useful context, not the answer |
| Term | prominent | normal | prompt focal point; identity anchor after reveal |
| Definition / primary meaning | absent | prominent | immediate answer feedback |
| Example / usage | absent | normal | readable evidence of use |
| Mnemonic | absent | subtle | useful support without competing with meaning |
| Rich Content | absent | quiet | optional material after the lexical core |
| Hint | interactive, clearly signalled | absent | progressive retrieval support |

Do not interpret these names as font-size presets. The Editorial theme decides how prominence is expressed through typography, contrast, spacing, and selective surfaces, with Light/Night Mode and responsive behavior preserved.

Two important exceptions must be tested:
- A long, informative example may need more visual weight than the default normal.
- A mnemonic may be essential for one note and should remain visible and readable even when its default is subtle.

If these exceptions cannot be handled through content and component semantics, record the use case before proposing a template-level override. Do not add per-note CardConfig prominence settings at this stage.

### Prominence is not the old Compact mode

The proposed semantic prominence vocabulary is distinct from a layout-density or sizing mode such as the earlier Compact Front treatment:

- **Prominence** describes the attention/importance a component should receive relative to other content.
- **Compact / reading / auto** (where supported as presentation modes) describes how content is composed or fitted: density, scale, alignment, and related layout behavior.

A Term can therefore be prominent while using a compact composition. A long Example can remain normal in prominence while naturally occupying more vertical space. The theme should translate these axes separately; do not treat the four prominence levels as aliases for font sizes or Compact settings.

## 5. Does the existing composition model suffice?

**Initial assessment: yes for order and metadata placement; unproven for a few visual relationships.**

| Requirement | Existing mechanism | Assessment |
|---|---|---|
| Independent Front and Back order | flat component arrays | covered |
| Configurable metadata fields | Header field references | covered in principle; verify empty slots |
| Optional metadata | Anki conditional field rendering / empty fields | verify collapsed spacing and separators |
| Primary answer before examples | Back array order | covered |
| Distinguish meaning, usage, memory aid | component type + theme styling | covered in principle |
| Group meaning and usage into one continuous answer region | adjacent components + theme CSS | likely possible; test without nesting |
| Keep audio next to the example it belongs to | existing example/audio rendering | preserve existing behavior; verify real data |
| Make a particular item more prominent than its role default | not currently established | do not add a setting until a concrete need is proven |

The likely design challenge is **visual grouping**, not data composition. A theme can style adjacent Definition and Example components as one continuous lexical-core region while preserving their independent DOM/component semantics. First prototype that with scoped CSS and existing markup. Do not add a parent/child JSON model merely to create a shared visual boundary.

If a theme-only solution proves brittle, document the exact reusable relationship and compare the smallest generic extension against it. The proposal must explain empty-state behavior, interaction/focus behavior, responsive reflow, and migration. No extension is justified by this document alone.

## 6. Stress cases before implementation

Review the composition against these cases using the same structure:

1. POS, gender, and CEFR all present.
2. Only POS and CEFR present; gender absent.
3. All metadata absent.
4. Metadata fields replaced with unrelated fields (for example, register, domain, or frequency band).
5. Short Term and a long German compound.
6. One short definition versus several long definitions.
7. One example versus several; long multiline example; no examples.
8. Definitions and Examples with different item counts.
9. No mnemonic; a short mnemonic; a long/essential mnemonic.
10. No Rich Content; image/audio; long explanatory Rich Content.
11. Narrow phone width and Night Mode.

The review should look for hierarchy, awkward empty gaps, false pairings, overlong vertical rhythm, and control placement—not for final color/font micro-adjustments.

## 7. Decision gate

Before production CSS, schema, or runtime changes, owner review should answer:

- Does this reading order express the intended learning flow?
- Does the metadata strip remain generic and behave well with missing fields?
- Does the Back make the meaning immediately identifiable without making the examples feel secondary or detached?
- Can the theme visually group the lexical core without introducing a structural primitive?
- Are role-derived prominence defaults sufficient, with no new JSON setting?
- Which concrete stress case, if any, demonstrates a real limitation?

**Next implementation step only after approval:** create one isolated Anki test beside the existing test type, using the current components and schema. Preserve all existing interactions and User Action mappings. This is a focused visual review, not a request to repeat the full technical QA matrix.
