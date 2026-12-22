# Component and Data Model — Discussion Draft

> **Status:** Discussion draft for owner review. This is a conceptual proposal, not an accepted API, JSON Schema, implementation plan, or authorization to refactor the generator.

> **ELI5 —** A card is made from data, a way to show that data, and sometimes a task for the learner. This proposal separates those concerns so we do not need a new component every time content looks different.

## 1. Purpose and design principles

> **ELI5 —** We want a small set of building blocks that can describe many cards without turning JSON into a programming language.

The current component set grew incrementally as concrete use cases appeared. That was appropriate for a proof of concept, but similar responsibilities now appear under different names. Definition, Example, and Mnemonic use a shared list renderer; Questions is a list of prompts embedded inside Answer Input; Collection selects records for display but does not ask the learner to select an answer; Categorize and Sequence are distinct tasks with their own attempt models.

The next step should be a **functional model review**, not an immediate code rewrite.

Guiding principles:

1. **One data structure should support multiple meanings.** A list can contain definitions, examples, prompts, options, or hints.
2. **Meaning is not behavior.** A semantic role may influence visual defaults, but it must not silently change parsing, persistence, or evaluation.
3. **Presentation is not data shape.** A table can be shown as one column, several columns, or a full record.
4. **Automatic transformations are not learner actions.** Sorting or sampling records differs from asking a learner to select or reorder them.
5. **Tasks own their answer model.** Assigning relations and reordering items are different problems and should not be forced into one generic Activity engine.
6. **Theme is visual, not content data.** Colors, fonts, spacing, surfaces, and control appearance belong to the rendering theme.
7. **Native Anki generation and template interaction are different responsibilities.** Native Cloze creates Anki cards; Progressive Cloze can be a Reveal profile on one card.
8. **No speculative universal engine.** Share parsing and low-level helpers only when their contracts genuinely match.

The intended outcome is a model that is easier to explain, configure, render, test, and extend.

## 2. The model as a whole

> **ELI5 —** First define the field's structure. Then decide what to show. Only after that decide what the learner should do.

The proposed conceptual layers are:

| Layer | Question answered | Examples |
|---|---|---|
| Source | Where does the value come from? | Anki note field |
| Shape | How is the logical data organized? | Scalar, List, Table |
| Column metadata (optional) | Does the table need meaningful column names or special properties? | column1, short, id |
| Role | What does the content mean? | Term, Definition, Example, Prompt |
| Presentation | Which data is visible and in what order? | Column projection, All, Step, Limit, source/random/sorted order |
| Task / Interaction | What does the learner do? | View, Reveal, Assign, Reorder, Answer |
| Evaluation | How is the response checked? | Regex, selected-ID comparison, relation or order comparison |

**Serialization is no longer treated as an independent model layer.** Shape defines both the logical structure and its standard parsing grammar. A parser still implements that grammar, but the configuration should not repeat information already implied by Shape.

Theme sits alongside these layers. It turns semantic information and component state into typography, composition, colors, spacing, and controls. Theme is not a property of note content.

~~~mermaid
flowchart TD
    A["Anki note field"] --> B{"Does Anki need to generate native Cloze cards?"}
    B -->|Yes| C["Anki Cloze adapter"]
    B -->|No| D{"What is the field Shape?"}
    D -->|Scalar| E["Read the whole field"]
    D -->|List| F["Parse records using List rules"]
    D -->|Table| G["Parse rows and columns using Table rules"]
    E --> H["Normalized data"]
    F --> H
    G --> H
    H --> I["Role + Presentation"]
    I --> J{"What does the learner do?"}
    J -->|Nothing| K["View"]
    J -->|Reveal content progressively| L["Reveal"]
    J -->|Choose options| M["Assign: Select profile"]
    J -->|Assign categories| N["Assign: Categorize profile"]
    J -->|Change order| O["Reorder"]
    J -->|Enter a response| P["Answer"]
    M --> Q["Task-specific state and evaluation"]
    N --> Q
    O --> Q
    P --> Q
    K --> R["Theme renders the result"]
    L --> R
    Q --> R
    C --> R
~~~

This is a conceptual map, not a one-to-one mapping to Python modules. Select is shown as an Assign profile, not a separate top-level Task.

## 3. Anki fields and data structure

> **ELI5 —** Anki fields already support HTML. We need to decide whether to read a field as one value, a list of records, or a table.

### 3.1 Anki fields already support HTML

> **ELI5 —** Plain text and formatted markup are content in the same Anki field.

Anki stores field content in an HTML representation. A simple value such as **Hund** and a formatted value such as **&lt;b&gt;Hund&lt;/b&gt;** are content in the same kind of field. Normal field replacement preserves formatting; Anki's **text:** filter strips HTML when plain text is needed.

Therefore, **Text and HTML should not be competing storage formats** in our conceptual model. Rich rendering and plain-text extraction are ways to consume content, not different physical field types.

The generator should not guess that content is HTML based on angle brackets. It should use Anki's native field behavior by default; stripping formatting should be explicit and justified by a real use case.

Source: [Anki Manual — Field Replacements and HTML Stripping](https://docs.ankiweb.net/manual/templates/fields).

### 3.2 Shape defines structure and parsing rules

> **ELI5 —** Shape says how many records are in the field and which standard separators divide them.

Shape is the only public structural choice:

| Shape | Logical structure | Standard parsing rule |
|---|---|---|
| Scalar | One logical value | The whole field, without splitting |
| List | N ordered records | **\|** separates records |
| Table | N records × M columns | **\\n\|** separates rows; **~** separates columns |

Examples:

~~~text
Scalar:
<b>Hund</b>

List:
dog | Hund | canine

Table:
| dog ~ Hund ~ der Hund ist ein Tier
| cat ~ Katze ~ die Katze ist ein Tier
~~~

A separate **serialization: native/delimited** setting adds no useful information: **shape: scalar** already means “do not split the field”, **shape: list** means “use List grammar”, and **shape: table** means “use Table grammar”.

The physical representation does not disappear. The parser still needs an exact grammar. It simply belongs to the definition of Shape rather than being duplicated as a separate configuration axis.

These three forms are an intentionally small starting set. Nested arrays, arbitrary trees, and generic JSON documents are not needed for the current use cases.

### 3.3 Column metadata is optional

> **ELI5 —** A simple table can be parsed without describing its columns. Add names and types only when they are actually needed.

When column metadata is absent, the generator assigns positional names: **column1**, **column2**, **column3**, and so on. Values are treated as text by default; cells may contain HTML.

Explicit column definitions are useful when we need:

| Property | When to declare it |
|---|---|
| name | When configuration must refer to a column by a meaningful name |
| type | When a value really needs to be treated as a number or Boolean rather than text |
| key / identity | When an interactive task needs a stable identifier |
| semantic role | When a column has a specific meaning: label, detail, prompt, expected position |
| rendering hint | Only when Anki's native HTML behavior is not enough |

**Do not infer types automatically.** A value such as **001** should not unexpectedly become the number **1**, and an HTML fragment should not become a special data type. Keeping values as text by default is safer.

For example, a table without Column metadata:

~~~text
| 001 ~ Hund ~ der Hund ist ein Tier
| 002 ~ Katze ~ die Katze ist ein Tier
~~~

is available as **column1**, **column2**, and **column3**. A simple projection can select **column2** and **column3**. When meaningful names such as **id**, **short**, and **rich** are needed, they can be declared explicitly.

**Column identity and row identity are different questions.** Automatic column names do not create stable row IDs. Tasks such as Reorder or Categorize still need a reliable way to identify records; row text is not always suitable because it may repeat or change.

### 3.4 Delimiter grammar

> **ELI5 —** Each Shape has standard separators. We need to define what happens when the same character appears inside content.

The proposed initial grammar:

- Scalar does not use structural separators.
- List uses **\|** between records.
- Table uses **\\n\|** between rows and **~** between columns.

Users should not have to repeat these rules in every field configuration. Custom separators should be added only when a real use case requires them.

> ❓ **Open question —** Escaping, quoted values, empty cells, line breaks, literal delimiters inside HTML, and malformed rows need one documented grammar. The current tokenizer already handles some delimiter/escaping cases, but a new model must not assume that every arbitrary HTML fragment can safely be split by a character delimiter.

## 4. Role, Label, and Emphasis

> **ELI5 —** Role says what a piece of content is. Label is the text printed as its heading. Emphasis says how visually prominent it should be.

These concepts should not be collapsed.

| Concept | Meaning | Example |
|---|---|---|
| Role | Stable semantic meaning | definition, example, mnemonic, prompt |
| Label | Optional visible wording | Meaning, In context, Memory aid |
| Emphasis | Optional prominence override | primary, secondary |

A Role is not merely a translated heading. It gives the theme and renderer a semantic signal. For example, the Editorial theme may render a Definition as primary reading content, an Example as supporting prose, and a Mnemonic as a memory aid.

However, Role must **not** change:

- how the field is parsed;
- the number or identity of records;
- whether a learner response is stored;
- how correctness is evaluated.

Label is literal presentation copy. Emphasis may become an override if a real use case requires it, but should not be added as a large scale of arbitrary numeric weights prematurely.

Likely roles include: **term**, **definition**, **example**, **mnemonic**, **prompt**, **option**, **explanation**, **item**, and **result**. This list is illustrative, not final.

> ❓ **Open question —** Should Role be explicitly configured for every content block, inferred from a semantic component/task, or defaulted by the consumer? Prefer the least configuration that remains unambiguous.

## 5. Presentation: projection, rows, and ordering

> **ELI5 —** Presentation decides which parts of the data are visible and how many records the learner sees at once. It does not change the underlying data.

Presentation should be independent of Shape. The same Table may be displayed in several ways.

### 5.1 Field projection

> **ELI5 —** A table can contain many columns while one view shows only the useful few.

For a Table, Presentation may choose a subset and order of columns:

~~~text
Source record:
id ~ short ~ rich

Projection ["short"]:
Hund

Projection ["short", "rich"]:
Hund
der Hund ist ein Tier

Projection ["id", "short", "rich"]:
dog
Hund
der Hund ist ein Tier
~~~

The projection answers **which values are visible**. Theme decides how the selected values are composed visually — for example, as a heading and supporting text rather than a literal grid.

For Scalar, projection is normally unnecessary. For List, the record itself is the displayed value unless a future list-item schema introduces multiple named fields.

### 5.2 Record visibility

> **ELI5 —** A list can show every record, one record at a time, or only a limited slice.

Candidate modes:

| Mode | Meaning |
|---|---|
| all | Show every record |
| step | Show one record at a time with previous/next navigation |
| limit | Show a bounded number of records |

**Step** is a presentation/navigation policy. It does not imply a learner answer, score, or correctness state.

**Reveal** is different: it is a learner-controlled progression through hint levels or hidden information. It belongs to the non-evaluative interaction family described below, even if its UI also has a next button.

> ❓ **Open question —** Should **limit** mean a hard truncation, an initial visible count with “Show more”, or both as separate modes? The current product has several related historical settings; the redesigned contract should use one clear vocabulary.

### 5.3 Record ordering and sampling

> **ELI5 —** The program may preserve, shuffle, or sort data; asking the learner to reorder it is a different task.

| Operation | Owner | Meaning |
|---|---|---|
| Source order | Presentation | Preserve author order |
| Random order | Presentation/runtime | Shuffle records for display |
| Sort by column | Data/presentation transform | Order records by a declared value |
| Reorder | Learner task | Learner changes the sequence |

Do not call all four operations “sorting”.

Random order is not a semantic sort. Reorder is not an automatic transformation. For interactive tasks, a stable row identity is required so the submitted order can be restored and evaluated.

If Front and Back must refer to the same randomized attempt, the order or selected record IDs must be preserved in attempt state; Back must not independently reshuffle.

## 6. Tasks and learner interaction

> **ELI5 —** A Task describes what the learner does. Different interaction variants can share an answer model while using different controls and constraints.

The proposed top-level vocabulary is:

| Pattern | Learner action | Evaluation |
|---|---|---|
| View | Read content; no answer | None |
| Reveal | Progressively uncover hints or fragments | None |
| Assign | Select items or connect sources to targets | Compare selected IDs or expected relations |
| Reorder | Move records into a sequence | Compare with canonical order |
| Answer | Enter a response to a prompt | Apply a validator |

### 6.1 View

> **ELI5 —** View shows information but does not ask the learner to submit an answer.

View is passive content display. It may still use All, Step, Limit, and automatic ordering. Those controls do not turn it into an evaluated exercise.

### 6.2 Reveal

> **ELI5 —** Reveal lets the learner uncover hints or hidden fragments in stages without grading an answer.

Reveal is a non-evaluative interaction. The learner advances through a sequence of hints or information levels. The current Hint component is the concrete starting point. Progressive Cloze can also be represented as Reveal: individual marked fragments are opened while previously revealed fragments remain visible.

Step and Reveal must not be conflated:

- Step navigates among peer records (for example, Example 1, Example 2, Example 3).
- Reveal advances through deliberately staged information (for example, ? → partial clue → fuller clue).

Neither requires correctness evaluation.

### 6.3 Select — a restricted Assign profile

> **ELI5 —** Choosing from options can be represented as assigning each option the state “selected”. It is a special case of Assign, not necessarily a separate Task.

Select means the learner chooses a subset from one pool of options. In a relation model, this can be represented by assigning each option to an implicit target **selected**. Single-select adds the constraint “exactly one”; multi-select adds an allowed cardinality range.

The minimal attempt state is the set of selected option IDs. Evaluation compares it with the expected set and checks the cardinality constraint.

This is an Assign profile with a dedicated selection interface (for example, radio/checkbox-style controls), not full categorization with two pools.

Do not confuse this with the current Collection **selection** option. Collection selection samples which source records are displayed; it is not the learner selecting an answer.

### 6.4 Assign — explicit relations between pools

> **ELI5 —** Assign connects items from one pool to items in another. Categorize is an Assign profile with explicit targets.

Assign is the broader pattern for building relations:

- there is a source pool;
- there may be an explicit target/category pool;
- the learner creates relations between sources and targets;
- expected relations define correctness;
- many-to-many relations are allowed when the profile permits them.

The current Categorize component is an Assign profile with two explicit pools. Formally, expected relations can be represented as a subset of the Cartesian product:

**R ⊆ Sources × Targets**

This is not generic graph editing. The initial Categorize contract should preserve its current many-to-many semantics.

Select uses the same general idea of a relation, but with one pool and an implicit selected target. The controls and constraints differ between these profiles.

### 6.5 Reorder

> **ELI5 —** Reorder asks the learner to rearrange items; it is not automatic sorting.

Reorder means the learner changes the order of records. The task needs stable item identities and a canonical order for evaluation.

This is the current Sequence pattern. It must remain distinct from automatic sorting. Although order can also be modeled mathematically as an item-to-position mapping, its rules and evaluation differ from Assign; we should not merge them merely because their mathematical representations look similar.

### 6.6 Answer

> **ELI5 —** Answer asks the learner to enter a response that can be checked.

Answer means the learner enters a response to a prompt. The task owns:

- an optional prompt source, often a List of alternative questions;
- prompt-selection behavior;
- a response control (initially text input);
- a validator;
- an attempt record sufficient to restore the same prompt and response on Back.

Regex Input is one implementation of Answer, not necessarily a permanent top-level component name. Regex is one validator, not the whole Answer model.

Candidate validators include exact string, normalized string, and regex. More complex linguistic evaluation is outside the initial proposal.

## 7. Evaluation and attempt state

> **ELI5 —** Interaction records what the learner did. Evaluation decides whether that response matches the expected result. They are related, but they are not the same thing.

For tasks that have responses, keep three responsibilities distinguishable:

1. **Input contract:** what response is accepted (text, selected IDs, relation map, ordered IDs).
2. **Attempt state:** what the learner actually submitted, including enough context to restore the same task on Back.
3. **Evaluator:** how the submitted response is compared with the expected data.

Examples:

| Task / profile | Attempt state | Evaluation |
|---|---|---|
| View | None | None |
| Reveal | Revealed level/index | None |
| Assign: Select | Selected option IDs | Set and cardinality comparison |
| Assign: Categorize | Source ID → selected target IDs | Relation comparison |
| Reorder | Ordered item IDs | Position-by-position comparison |
| Answer | Selected prompt + typed response | Validator such as Regex |

Do not introduce a universal evaluator. Categorize relation comparison, Select subset comparison, and Sequence order comparison are different domain rules. Common identity and guarded persistence primitives may be reused, but answer models and evaluators should remain specialized to their task or profile.

## 8. Cloze: native generation and Progressive Reveal

> **ELI5 —** Cloze can mean two related but different things: Anki can generate cards from deletions, and a template can progressively reveal several deletions on one card.

### 8.1 Native Anki Cloze generation

> **ELI5 —** In native mode, Anki reads Cloze markers and creates separate cards itself.

Native Cloze remains an Anki mechanism:

- the note uses Anki's Cloze note type;
- the field contains markup such as **{{c1::Germany}}**;
- the card template uses Anki's **{{cloze:Text}}** filter;
- Anki determines which index to hide and generates the cards.

Important rules:

- All fragments with the same index, such as c1, are hidden together on one Cloze card.
- Different indices (c1, c2) create different cards, not successive reveal steps on one card.
- Repeating c1 does not define the order in which individual fragments are revealed.

For example, in:

~~~text
{{c1::test}} this | {{c1::test}} that
~~~

Anki treats both deletions as members of the same c1 group and hides them simultaneously. The **|** character has no special meaning to Anki; in our model it may be a List record separator.

### 8.2 Progressive Cloze as a Reveal profile

> **ELI5 —** When the learner should open deletions one at a time, that is a Reveal interaction over Cloze-like content.

Progressive Reveal solves a different problem: multiple fragments on one card are uncovered one by one, usually by pressing Next. Previously revealed fragments remain visible while later ones stay hidden.

This is not the standard behavior of the **{{cloze:Text}}** filter. A progressive mode needs:

- individually identifiable fragments;
- a defined reveal order;
- state for the current step;
- a rule for keeping previously revealed fragments visible.

Progressive Cloze should therefore be treated as a **Reveal profile**, not a separate universal Task. It may use Cloze markers as its source markup, but the technical method for preserving individual fragment boundaries in Anki's rendered HTML must be tested with a prototype. Do not assume the native filter alone is sufficient.

The generator may support both scenarios: a small adapter for native Anki card generation and separate Reveal behavior for progressive uncovering. It should not reproduce Anki's complete card-generation mechanism or build a universal Cloze Engine.

The note-type requirement must be documented for native mode. Whether the generator can validate that type or only warn about it is an implementation question.

References: [Anki Manual — Cloze Deletion](https://docs.ankiweb.net/manual/editing#cloze-deletion), [Field Replacements](https://docs.ankiweb.net/manual/templates/fields), and an example discussion of [incremental reveal of clozes](https://forums.ankiweb.net/t/how-to-cloze-deletion-in-successive-order/29847).

## 9. Theme boundary

> **ELI5 —** The model says what the card means and does. The theme decides how it looks.

Theme should not be stored as a per-content role or as a visual choice on every block. The rendering theme owns:

- color palette and Light/Night mappings;
- font families, typographic scale, line height, and tracking;
- spacing, widths, alignment, and responsive composition;
- borders, surfaces, radii, and shadows;
- focus, active, selected, disabled, correct, and incorrect states;
- visual mapping from semantic Roles to typographic prominence.

Role is a semantic input to the theme, not a theme setting. A Definition can receive Editorial's reading typography and a future theme's entirely different treatment without changing its data or task.

The current Component Mode config contains **theme: "editorial"**. The owner preference is to move theme choice out of the card's content JSON and into a generation/profile/build-level choice. The exact CLI/API mechanism is not decided here.

## 10. Approximate JSON model — simple to complex

> **ELI5 —** The examples show what a future configuration could look like. They are teaching sketches, not valid configurations for the current generator.

The examples deliberately use a small vocabulary. Exact property names, nesting, defaults, and schema version remain open. No example below should be copied into the current generator as-is.

### 10.1 Scalar content

> **ELI5 —** Show one value from one Anki field.

~~~json
{
  "name": "Simple vocabulary",
  "front": [
    {
      "kind": "content",
      "source": { "field": "Term" },
      "shape": "scalar",
      "role": "term"
    }
  ],
  "back": []
}
~~~

A single Anki field is displayed as a Term. No custom parser or learner task is required.

### 10.2 List content with different semantic roles

> **ELI5 —** The same List structure can mean definitions, examples, or mnemonics.

~~~json
{
  "field_content": {
    "Definitions": { "shape": "list" },
    "Examples": { "shape": "list" },
    "Mnemonics": { "shape": "list" }
  },
  "back": [
    {
      "kind": "content",
      "source": { "field": "Definitions" },
      "role": "definition",
      "presentation": {
        "rows": "step",
        "order": "source"
      }
    },
    {
      "kind": "content",
      "source": { "field": "Examples" },
      "role": "example",
      "presentation": {
        "rows": "step",
        "order": "source"
      }
    },
    {
      "kind": "content",
      "source": { "field": "Mnemonics" },
      "role": "mnemonic",
      "presentation": {
        "rows": "all",
        "order": "source"
      }
    }
  ]
}
~~~

One List shape and one Content View mechanism serve three roles. The List separator convention is part of the Shape and is not repeated in each configuration entry.

### 10.3 Table without Column metadata

> **ELI5 —** A table can be used without declaring column names and types.

~~~json
{
  "field_content": {
    "VocabularyRows": {
      "shape": "table"
    }
  },
  "back": [
    {
      "kind": "content",
      "source": { "field": "VocabularyRows" },
      "role": "example",
      "presentation": {
        "fields": ["column2", "column3"],
        "rows": "all",
        "order": "source"
      }
    }
  ]
}
~~~

When Column metadata is omitted, columns are named column1, column2, column3, and so on. Here Presentation shows the second and third columns of each row. When meaningful names, types, or keys are needed, column definitions can be added explicitly.

### 10.4 Answer task with a prompt list

> **ELI5 —** Pick one question from a list, collect the learner's response, and check it.

~~~json
{
  "front": [
    {
      "kind": "task",
      "task": "answer",
      "id": "main-qa",
      "prompt": {
        "source": { "field": "Questions" },
        "shape": "list",
        "choose": "random_one"
      },
      "response": {
        "kind": "text"
      },
      "evaluation": {
        "kind": "regex",
        "pattern_source": { "field": "AnswerRegex" }
      }
    }
  ],
  "back": [
    {
      "kind": "task_result",
      "for": "main-qa"
    },
    {
      "kind": "content",
      "source": { "field": "Term" },
      "shape": "scalar",
      "role": "term"
    }
  ]
}
~~~

Questions are a prompt source for the Answer task, not a separate visual component. The same selected prompt and submitted response must be restored on Back.

### 10.5 Assign: Categorize profile

> **ELI5 —** The learner links source items to explicit categories; a relation table describes the correct links.

~~~json
{
  "front": [
    {
      "kind": "task",
      "task": "assign",
      "mode": "categorize",
      "id": "city-categories",
      "source_pool": { "field": "Cities" },
      "target_pool": { "field": "Categories" },
      "expected_relations": {
        "field": "CityCategoryRelations",
        "shape": "table",
        "columns": [
          { "name": "source_id", "type": "text" },
          { "name": "target_id", "type": "text" }
        ]
      },
      "cardinality": "many_to_many"
    }
  ],
  "back": [
    {
      "kind": "task_result",
      "for": "city-categories"
    }
  ]
}
~~~

This is an Assign profile with two explicit pools and many-to-many relations. The example does not require all interaction types to share one universal interface.

### 10.6 Assign: Select profile

> **ELI5 —** Choosing from one pool is Assign with an implicit selected target and a limit on how many items may be selected.

~~~json
{
  "front": [
    {
      "kind": "task",
      "task": "assign",
      "mode": "select",
      "id": "capital-choice",
      "options": { "field": "Cities" },
      "cardinality": {
        "min": 1,
        "max": 1
      },
      "expected_selected_ids": {
        "field": "CorrectCities"
      }
    }
  ],
  "back": [
    {
      "kind": "task_result",
      "for": "capital-choice"
    }
  ]
}
~~~

No explicit category pool is required: the learner forms a selected subset. Single-select sets the minimum and maximum number of selected items to one; multi-select permits more than one ID. The exact properties in this sketch are illustrative.

### 10.7 Reorder task over a Table

> **ELI5 —** The learner moves table records into the expected order.

~~~json
{
  "field_content": {
    "Clauses": {
      "shape": "table",
      "columns": [
        { "name": "position", "type": "number", "key": true },
        { "name": "clause", "type": "text" }
      ]
    }
  },
  "front": [
    {
      "kind": "task",
      "task": "reorder",
      "id": "sql-order",
      "items": { "field": "Clauses" },
      "identity": "position",
      "value": "clause",
      "canonical_order": {
        "by": "position",
        "direction": "ascending"
      }
    }
  ],
  "back": [
    {
      "kind": "task_result",
      "for": "sql-order"
    }
  ]
}
~~~

Explicit column names are useful here: the task needs a value field, a canonical position field, and stable record identity. The learner changes the order; the canonical order is retained for evaluation.

### 10.8 Native Anki Cloze adapter

> **ELI5 —** In native mode, Anki generates cards from Cloze markers itself.

~~~json
{
  "front": [
    {
      "kind": "anki_cloze",
      "source": { "field": "Text" }
    }
  ]
}
~~~

The note must use an Anki Cloze note type. The generator is responsible for the correct Anki replacement, not for reimplementing card generation.

### 10.9 Progressive Cloze through Reveal

> **ELI5 —** Multiple deletions on one card are uncovered one by one, while earlier reveals stay visible.

~~~json
{
  "front": [
    {
      "kind": "task",
      "task": "reveal",
      "id": "incremental-cloze",
      "source": { "field": "Text" },
      "presentation": {
        "kind": "cloze",
        "unit": "marked_fragment",
        "order": "source",
        "reveal": "one_by_one",
        "retain_revealed": true
      }
    }
  ]
}
~~~

This is a conceptual example, not a claim that the current Anki filter already exposes every required fragment boundary. Reveal stores the current step and opens deletions in order. Native Anki Cloze generation and Progressive Reveal are different responsibilities.

## 11. How to choose a building block

> **ELI5 —** Start with the data structure, then ask what the learner must do. The answer should point to a small, recognizable pattern.

~~~mermaid
flowchart TD
    A["Start with an Anki field"] --> B{"Does Anki need to generate native Cloze cards?"}
    B -->|Yes| C["Anki Cloze adapter"]
    B -->|No| D{"What is the field Shape?"}
    D -->|One value| E["Scalar"]
    D -->|Records separated by delimiter| F["List"]
    D -->|Rows and columns| G["Table"]
    E --> H{"What does the learner do?"}
    F --> H
    G --> H
    H -->|Nothing| I["Content View + Presentation"]
    H -->|Reveal hidden content| J["Reveal, including Progressive Cloze"]
    H -->|Choose options| K["Assign: Select profile"]
    H -->|Assign categories| L["Assign: Categorize profile"]
    H -->|Change item order| M["Reorder"]
    H -->|Enter a response| N["Answer"]
~~~

A useful diagnostic is:

- If only the **meaning** changes, consider a Role.
- If only the visible heading changes, use a Label.
- If only the **visible prominence** changes, consider an Emphasis override.
- If only the **visible subset of columns/records** changes, use Presentation.
- If the learner's **action or saved answer model** changes, it may be a different Task or Task profile.
- If only the **visual language** changes, change the Theme, not the content model.
- If the way a field is split changes, first check whether that is already described by a different Shape.

## 12. Mapping the current components to the proposed model

> **ELI5 —** We are not throwing away the current implementation. We are asking what job each current piece should have in the new vocabulary.

| Current component | Proposed conceptual home | Initial recommendation |
|---|---|---|
| term | Scalar Content View, role term | Keep its semantic treatment |
| definition_list | List Content View, role definition | Candidate to merge at public-config level |
| example_list | List Content View, role example | Candidate to merge at public-config level |
| mnemonic | List Content View, role mnemonic | Candidate to merge at public-config level; Reveal may be a separate task |
| rich_content | Native field/document Content View | Keep as a way to render a complete field, not a separate media system |
| hint | Reveal task over a List | Keep behavior distinct from Step navigation |
| regex_input + answer_reveal | Answer task + task result | One public task contract may have separate Front/Back renderers |
| categorize + categorize_reveal | Assign: Categorize profile + task result | Preserve the many-to-many model |
| sequence + sequence_reveal | Reorder task + task result | Preserve the ordered-ID model |
| collection | Table Content View with projection, sampling, and ordering | Reassess; current row sampling is not learner selection |
| cloze | Anki-native Cloze generation + optional Progressive Reveal profile | Keep native card generation and interactive reveal as distinct behaviors |

This table is a classification hypothesis, not a removal or migration decision. Internal renderers may remain separate even when public configuration is unified.

Select is not a separate top-level Task here: it is an Assign profile. The selection interface and categorization interface do not need to be identical.

## 13. Architecture implications and implementation boundaries

> **ELI5 —** Share data and rules where they genuinely match. Do not force different learner actions through one universal interface.

A possible implementation boundary is:

~~~mermaid
flowchart LR
    A["Anki Fields"] --> B["Shape-aware field interpretation"]
    B --> C["Normalized Scalar / List / Table"]
    C --> D["Presentation Projection"]
    D --> E["Theme Renderer"]
    C --> F["Task-specific Controller"]
    F --> G["Task-specific Attempt State"]
    G --> H["Task-specific Evaluator"]
    H --> I["Back Result Renderer"]
    E --> J["Generated Anki Card"]
    I --> J
    K["Anki Cloze Adapter"] --> J
    L["Progressive Reveal Controller"] --> F
~~~

Possible responsibilities:

- **Python configuration layer:** validate field references, Shape, optional column definitions, task pairing, and allowed options. It does not read the user's actual note values.
- **Field/Shape layer:** generate Anki replacements and, where needed, invoke Scalar/List/Table parsers. A separate public Serialization axis is not needed.
- **Normalized data contract:** describe scalar values, list records, and table rows/columns consistently.
- **Presentation layer:** project columns, choose record visibility, and declare automatic ordering.
- **Task runtimes:** own only the interaction and state they require. Read-only content should not need JavaScript.
- **Assign profiles:** may share a selected-relation model, but Select and Categorize keep different controls and constraints.
- **Reorder runtime:** keeps its own ordered-ID contract and evaluation.
- **Evaluators:** remain specialized to the semantics of each task or profile.
- **Theme assets:** map roles and states to visual composition without taking ownership of task logic.
- **Cloze adapter:** emits Anki's native replacement. Progressive Reveal separately controls staged uncovering and must not reproduce Anki's card generation.

Do not infer that every box must become a new Python package or JavaScript module. The diagram describes responsibilities, not a mandatory file tree.

Do not merge Categorize, Select, and Sequence into a universal Activity Engine just because their answers can be represented with relations or IDs. A shared data model is useful where it removes real duplication; different invariants and learner actions should remain explicit.

## 14. Open questions to validate before architecture work

> **ELI5 —** These are the decisions we must settle before changing the code. A good proposal makes uncertainty visible instead of hiding it in configuration defaults.

1. ❓ **Role defaults:** Which roles are necessary initially, and when should Role be inferred rather than explicitly configured?
2. ❓ **Emphasis:** Do we need an explicit prominence override, or are semantic Role defaults enough for the first release?
3. ❓ **Shape grammar:** Are fixed Scalar/List/Table rules (|, \n|, ~) sufficient, or is there a real use case for custom separators?
4. ❓ **HTML and delimiters:** Which HTML fragments must be supported inside List/Table, and what escaping/quoting grammar makes parsing reliable?
5. ❓ **Column metadata:** Are positional names column1...columnN and text values by default sufficient? When do we truly need named columns, types, and keys?
6. ❓ **Row identity:** How should interactive tasks obtain stable row identity when a table has no declared key?
7. ❓ **Projection:** Are fields: [column2, column3] and named fields for explicit schemas sufficient?
8. ❓ **Presentation modes:** What exactly distinguishes Step, Limit, Expand, and Reveal? Which are presentation policies and which are learner interactions?
9. ❓ **Ordering:** What is the default for source/random/sorted order, and how is randomized Front state restored on Back?
10. ❓ **Collection:** Is Collection a reusable Table View, a temporary convenience component, or a capability that should later be consumed by task patterns?
11. ❓ **Assign profiles:** Are Select and Categorize sufficient profiles? Which cardinality rules are needed for selecting one or multiple items?
12. ❓ **Assign identity:** What is the most ergonomic way to store expected Categorize relations and stable source/target IDs?
13. ❓ **Answer:** Which validators are needed now (Regex only, or exact/normalized exact as well)? How should prompt selection be restored?
14. ❓ **Cloze:** Which scenarios should be supported: native Anki generation only, Progressive Reveal, or both? Can individual deletion boundaries be obtained from Anki's native HTML output, or is a separate renderer/adapter needed?
15. ❓ **Theme selection:** Where should a theme be selected if it is not part of the card's content JSON — CLI option, build profile, or generator-level default?
16. ❓ **Migration and field metadata:** Which config version should carry the new model, and where should Shape/Column metadata be declared once so that two consumers do not interpret one field differently?

## 15. Suggested validation and delivery sequence

> **ELI5 —** Agree on the rules first, draw the intended cards second, and only then redesign the code.

1. **Validate vocabulary:** agree on Source, Shape, optional Column metadata, Role, Label, Presentation, Task, Evaluation, and Theme. Do not introduce Serialization as a separate user-facing axis.
2. **Validate data shapes:** use real Anki examples for Scalar, List, and Table, including HTML in a value and delimiters inside content.
3. **Validate Column metadata:** confirm simple tables work with column1...columnN, and explicit schemas are needed only for meaning, types, or identity.
4. **Validate Presentation:** draw one List in All and Step, and one Table projected to one, two, and all columns.
5. **Validate task contracts:** draw Front, attempt state, and Back for Reveal (including Progressive Cloze), Assign (Select and Categorize profiles), Answer, and Reorder.
6. **Create the SVG atlas:** one SVG per functional pattern, showing Front, Back, key states, and responsive composition. SVG explains the visual contract; Markdown specifies data and behavior.
7. **Write task/content contracts:** define input, output/attempt state, evaluation, empty state, and failure behavior for each pattern.
8. **Propose the public JSON shape:** check the examples in this document against real card authoring. Remove settings that do not solve a concrete use case.
9. **Only then prepare implementation slices:** first data/presentation foundations, then one content family or task profile at a time. Do not combine a conceptual rewrite with a broad CSS rewrite.

A phase is validated only when the owner accepts the model and representative SVGs. No code change is authorized by this discussion draft.

## 16. Glossary and references

> **ELI5 —** This glossary keeps the same word from meaning different things in Python, JSON, CSS, and product discussions.

| Term | Definition |
|---|---|
| Source | Physical Anki field or other declared input |
| Shape | Scalar, List, or Table; also defines the standard parsing grammar |
| Column metadata | Optional names, types, and properties for Table columns |
| Role | Semantic meaning of content |
| Label | Literal visible heading |
| Emphasis | Visual prominence |
| Presentation | Projection, record visibility, and automatic ordering |
| Task | Learner-facing action pattern |
| Assign profile | Relation-building variant: Select or Categorize |
| Attempt | Saved learner response and required task context |
| Evaluation | Comparison of an attempt with expected data |
| Theme | Visual language for the card |
| Anki Cloze adapter | Bridge to Anki's native Cloze card generation |
| Progressive Reveal | Stepwise uncovering of fragments on one card |

References:

- [Anki Manual — Field Replacements](https://docs.ankiweb.net/manual/templates/fields)
- [Anki Manual — Cloze Deletion](https://docs.ankiweb.net/manual/editing#cloze-deletion)
- [Anki Manual — Adding and Editing Notes](https://docs.ankiweb.net/manual/editing)
- [Anki Forums — Cloze deletion in successive order](https://forums.ankiweb.net/t/how-to-cloze-deletion-in-successive-order/29847)
- [Current project architecture](../ARCHITECTURE.md)
- [Current implementation status](../STATUS.md)
- [Historical field-content research](UNIVERSAL_CONTENT_MODEL.md)

**Final boundary:** This document proposes a language for discussing the system. It does not settle the final JSON API, component names, CSS structure, or implementation sequence.
