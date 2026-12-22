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
7. **Anki-native features remain Anki-native.** Cloze is an Anki card-generation mechanism, not another ordinary content shape.
8. **No speculative universal engine.** Share parsing and low-level helpers only when their contracts genuinely match.

The intended outcome is a model that is easier to explain, configure, render, test, and extend.

## 2. The model at a glance

> **ELI5 —** First understand what is in the field. Then decide which parts to show. Finally decide whether the learner has to do anything.

The proposed conceptual layers are:

| Layer | Question it answers | Examples |
|---|---|---|
| Source | Where does the value come from? | Anki note field |
| Serialization | How is structure encoded inside the field? | Native field content, delimited records |
| Shape | How many logical records and fields exist? | Scalar, List, Table |
| Column schema | What does each table column contain? | Text, Boolean, Number, key |
| Role | What does this content mean? | Term, Definition, Example, Prompt |
| Presentation | Which data is visible, and in what sequence? | Fields projection, All, Step, Limit, source/random/sorted order |
| Task / Interaction | What does the learner do? | View, Reveal, Select, Assign, Reorder, Answer |
| Evaluation | How is a learner response checked? | None, Regex, relation comparison, order comparison |

Theme sits beside these layers. It maps semantic information and component state to typography, layout, color, spacing, and controls. It is not a property of the note content.

~~~mermaid
flowchart TD
    A["Anki note field"] --> B{"Native Anki Cloze field?"}
    B -->|Yes| C["Anki Cloze adapter"]
    B -->|No| D{"Custom delimiters?"}
    D -->|No| E["Native field value"]
    D -->|List separator| F["List parser"]
    D -->|Row + column separators| G["Table parser"]
    E --> H["Normalized content"]
    F --> H
    G --> H
    H --> I["Role + Presentation"]
    I --> J{"Learner response required?"}
    J -->|No| K["View"]
    J -->|Reveal levels| L["Reveal"]
    J -->|Choose options| M["Select"]
    J -->|Map source to target| N["Assign"]
    J -->|Change sequence| O["Reorder"]
    J -->|Enter response| P["Answer"]
    M --> Q["Task-specific state / evaluation"]
    N --> Q
    O --> Q
    P --> Q
    K --> R["Theme renders the result"]
    L --> R
    Q --> R
    C --> R
~~~

This is a conceptual map, not a one-to-one mapping to Python modules.

## 3. Anki fields, serialization, and data shape

> **ELI5 —** Anki fields already contain HTML-capable content. The important question is not “text or HTML?” but “do we read the field as one value, split it into a list, or parse it as a table?”

### 3.1 Anki field content is HTML-capable

> **ELI5 —** Plain-looking text and formatted markup are both content of the same Anki field.

Anki stores field content in an HTML-capable form. A plain value such as **Hund** and formatted content such as **&lt;b&gt;Hund&lt;/b&gt;** are both values of the same field. Normal field replacement preserves formatting; the Anki **text:** filter strips formatting when plain text is needed.

Therefore, **Text and HTML should not be two competing storage formats** in our conceptual model.

For our purposes:

- **Rich rendering** means preserving author-supplied markup and Anki media references.
- **Plain-text extraction** means deliberately using text without formatting for a particular operation.
- These are rendering/consumption choices, not different physical field types.

The generator should not guess whether a string is HTML by inspecting angle brackets. The default should follow Anki's native field behavior; stripping formatting should be explicit and use-case-driven.

Reference: [Anki Manual — Field Replacements and HTML Stripping](https://docs.ankiweb.net/manual/templates/fields).

### 3.2 Serialization: native field content versus delimited structure

> **ELI5 —** Serialization tells the generator whether to leave the field alone or split it into structured records.

Serialization describes how the generator interprets structure within a field.

| Serialization concept | Meaning | Typical use |
|---|---|---|
| Native | Do not split the field; pass the field value through Anki's normal replacement | Scalar values and rich documents |
| Delimited | Parse separators to obtain records and, optionally, columns | Lists and hand-authored tables |

A delimited field is still an Anki field and may contain rich HTML fragments in values where the consumer supports them. Delimited does not mean “plain text only”.

The current schema uses **field_content.format** values such as **anki_html** and **delimited**, alongside **shape**. This proposal questions whether a future schema should call the first concept **serialization: native** and make the distinction clearer. That is a naming/design proposal, not a decision to rename the current key now.

### 3.3 Shape: Scalar, List, Table

> **ELI5 —** Shape tells us how many things are in the data and how they are grouped. It does not tell us how those things should look.

| Shape | Logical structure | Example |
|---|---|---|
| Scalar | One logical value | Hund |
| List | N ordered records | dog \| Hund \| canine |
| Table | N records × M named columns | dog ~ Hund ~ der Hund ist ein Tier |

A Table is a sequence of records. Each record has named columns. It does not have to be displayed as a visible grid: a table may be projected into a two-line item, a label/value pair, or a full record.

The three shapes are a deliberately small starting vocabulary. Nested arrays, arbitrary trees, and general-purpose JSON documents are not required by current use cases.

### 3.4 Column schema

> **ELI5 —** A table needs to tell us what each column means and how its values should be interpreted.

A column descriptor may need:

| Property | Responsibility |
|---|---|
| name | Stable column name used by configuration |
| type | Value interpretation, such as text, Boolean, or number |
| key / identity | Whether the column uniquely identifies a record |
| semantic role | Optional meaning such as label, detail, prompt, or expected position |
| rendering hint | Optional instruction to preserve rich content or extract plain text |

Do not treat HTML as a scalar data type. A text cell may contain ordinary text or author-supplied HTML. A Boolean column is still Boolean data even if the theme displays it as a quiet symbol.

A stable identity is important when interactive tasks save attempts. A row's display text should not be its identity: text can be edited, duplicated, or formatted differently.

> ❓ **Open question —** Should a record key be declared as a separate **key: true** property, or should the first column with a dedicated **id** type be the identity? The former keeps value types simpler; the latter is more explicit but adds another type.

### 3.5 Delimiter grammar

> **ELI5 —** Separators tell us where one record or column ends. We must define what happens when the same character appears inside the content.

Typical examples:

~~~text
List:
dog | Hund | canine

Table:
| dog ~ Hund ~ der Hund ist ein Tier
| cat ~ Katze ~ die Katze ist ein Tier
~~~

The conceptual distinction is:

- List: one separator divides records.
- Table: one separator divides rows, another divides columns.
- Column names and types describe the parsed values after splitting.

The exact delimiter grammar is not settled by this document.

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

> **ELI5 —** A task describes what the learner does. Two tasks may use the same data but require different state, controls, and evaluation.

The proposed task vocabulary is intentionally small:

| Pattern | Learner action | Evaluation |
|---|---|---|
| View | Read content; no answer | None |
| Reveal | Advance through hidden hints or levels | None |
| Select | Choose one or more options | Compare selected options with expected answers |
| Assign | Choose target categories for each source item | Compare submitted relations with expected relations |
| Reorder | Move records into a sequence | Compare submitted order with canonical order |
| Answer | Enter a response to a prompt | Apply a validator |

### 6.1 View

> **ELI5 —** View shows information but does not ask the learner to submit an answer.

View is passive content display. It may still use All, Step, Limit, and automatic ordering. Those controls do not turn it into an evaluated exercise.

### 6.2 Reveal

> **ELI5 —** Reveal lets the learner uncover clues in stages without grading an answer.

Reveal is a non-evaluative interaction. The learner advances through a sequence of hints or information levels. The current Hint component is the concrete starting point.

Step and Reveal must not be conflated:

- Step navigates among peer records (for example, Example 1, Example 2, Example 3).
- Reveal advances through deliberately staged information (for example, ? → partial clue → fuller clue).

Neither requires correctness evaluation.

### 6.3 Select

> **ELI5 —** Select asks the learner to choose one or more options from a pool.

Select means the learner chooses an option from a pool. It may be single-select or multi-select. A genuine Multiple Choice task needs its own answer state and evaluation contract.

Do not confuse this with the current Collection **selection** option. Collection selection samples which source records are displayed; it is not the learner selecting an answer.

> ❓ **Open question —** Multiple Choice is a useful possible task pattern, but it is not yet a delivered first-class task. Define single/multi-select behavior, correct-answer data, attempt persistence, and Back evaluation before adding it.

### 6.4 Assign

> **ELI5 —** Assign asks the learner to connect items from one pool to categories in another.

Assign is the precise name for the current Categorize model:

- there is a source pool;
- there is a target/category pool;
- for each source item, the learner selects one or more target items;
- expected relations define correctness;
- many-to-many relations are allowed.

Formally, expected relations can be represented as a subset of the Cartesian product:

**R ⊆ Sources × Targets**

This is not generic graph editing. The initial contract should remain the existing source-to-category assignment task, with its current many-to-many semantics.

### 6.5 Reorder

> **ELI5 —** Reorder asks the learner to rearrange items; it is not automatic sorting.

Reorder means the learner changes the order of records. The task needs stable item identities and a canonical order for evaluation.

This is the current Sequence pattern. It must remain distinct from automatic sorting.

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

| Task | Attempt state | Evaluation |
|---|---|---|
| View | None | None |
| Reveal | Revealed level/index | None |
| Select | Selected option IDs | Set/cardinality comparison |
| Assign | Source ID → selected target IDs | Relation comparison |
| Reorder | Ordered item IDs | Position-by-position comparison |
| Answer | Selected prompt + typed response | Validator such as Regex |

Do not introduce a universal evaluator. Categorize relation comparison and Sequence order comparison are different domain rules. Common attempt identity and guarded persistence helpers may be reused, but the answer models and evaluators should remain task-specific.

## 8. Cloze: an Anki-native adapter

> **ELI5 —** Cloze is not another kind of text list. Anki itself reads special deletion markers and creates the corresponding cards.

Cloze remains an Anki-native mechanism:

- the note uses Anki's Cloze note type;
- the field contains markup such as **{{c1::Germany}}**;
- the card template uses Anki's **{{cloze:Text}}** filter;
- Anki determines which deletion is hidden and generates the cards.

Therefore Cloze is not:

- a Shape alongside Scalar/List/Table;
- a Text-versus-HTML storage format;
- a regular learner task implemented by our JavaScript;
- a general-purpose Answer validator.

The generator may provide a small adapter that emits the correct Anki template replacement. It should not parse cloze syntax, reproduce Anki's card generation, or force Cloze into the generic task model.

The note type requirement should be documented clearly. Whether the generator can validate or only document that requirement is an implementation question.

References: [Anki Manual — Cloze Deletion](https://docs.ankiweb.net/manual/editing#cloze-deletion) and [Field Replacements](https://docs.ankiweb.net/manual/templates/fields).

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
    "Definitions": {
      "shape": "list",
      "serialization": {
        "kind": "delimited",
        "item_separator": "|"
      }
    },
    "Examples": {
      "shape": "list",
      "serialization": {
        "kind": "delimited",
        "item_separator": "|"
      }
    },
    "Mnemonics": {
      "shape": "list",
      "serialization": {
        "kind": "delimited",
        "item_separator": "|"
      }
    }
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

One List shape and one content-view mechanism serve three roles. Their default visual treatment can differ. The exact Role defaults and whether Role is required are still open.

### 10.3 Table projected into two visible fields

> **ELI5 —** Keep the full table as data, but show only two columns in this view.

~~~json
{
  "field_content": {
    "VocabularyRows": {
      "shape": "table",
      "serialization": {
        "kind": "delimited",
        "row_separator": "\n|",
        "column_separator": "~"
      },
      "columns": [
        { "name": "id", "type": "text", "key": true },
        { "name": "short", "type": "text" },
        { "name": "rich", "type": "text", "render": "rich" }
      ]
    }
  },
  "back": [
    {
      "kind": "content",
      "source": { "field": "VocabularyRows" },
      "role": "example",
      "presentation": {
        "fields": ["short", "rich"],
        "rows": "all",
        "order": "source"
      }
    }
  ]
}
~~~

The Table remains N × M. Presentation projects **short** and **rich** for every row. The theme decides whether **short** looks like a heading and **rich** like supporting text. The candidate **render** property is illustrative; it may be unnecessary if native Anki HTML behavior is sufficient.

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

### 10.5 Assign task with two pools and expected relations

> **ELI5 —** The learner links source items to target categories; a relation table describes the correct links.

~~~json
{
  "front": [
    {
      "kind": "task",
      "task": "assign",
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

The example makes the two pools and expected relation table explicit. It is a conceptual normalization of the current Categorize use case, not a proposal to replace its working data layout without review.

### 10.6 Reorder task over a Table

> **ELI5 —** The learner moves table records into the expected order.

~~~json
{
  "field_content": {
    "Clauses": {
      "shape": "table",
      "serialization": {
        "kind": "delimited",
        "row_separator": "\n|",
        "column_separator": "~"
      },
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

The learner changes the order; the canonical order is retained for evaluation. This is not a request for the program to sort the Front automatically.

### 10.7 Anki-native Cloze adapter

> **ELI5 —** Let Anki handle its own cloze markers and card generation.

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

This only illustrates the generator's responsibility to emit Anki's cloze replacement. The note must use an Anki Cloze note type. The exact public config shape is not decided.

## 11. How to choose a building block

> **ELI5 —** Start with the data, then ask what the learner must do. The answer should point to a small, recognizable pattern.

~~~mermaid
flowchart TD
    A["Start with an Anki field"] --> B{"Does Anki need to generate native cloze cards?"}
    B -->|Yes| C["Use Anki Cloze adapter"]
    B -->|No| D{"How is the field structured?"}
    D -->|One value/document| E["Scalar"]
    D -->|One separator between records| F["List"]
    D -->|Row and column separators| G["Table"]
    E --> H{"Does the learner respond?"}
    F --> H
    G --> H
    H -->|No| I["Content View + Presentation"]
    H -->|Reveal levels| J["Reveal task"]
    H -->|Choose options| K["Select task"]
    H -->|Assign targets to sources| L["Assign task"]
    H -->|Change item order| M["Reorder task"]
    H -->|Enter a response| N["Answer task"]
~~~

A useful diagnostic is:

- If only the **meaning** changes, consider a Role.
- If only the visible heading changes, use a Label.
- If only the **visible prominence** changes, consider an Emphasis override.
- If only the **visible subset of columns/records** changes, use Presentation.
- If the learner's **action or saved answer model** changes, it may be a different Task.
- If only the **visual language** changes, change the Theme, not the content model.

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
| categorize + categorize_reveal | Assign task + task result | Preserve the many-to-many model |
| sequence + sequence_reveal | Reorder task + task result | Preserve the ordered-ID model |
| collection | Table Content View with projection, sampling, and ordering | Reassess; its current row sampling is not learner Select |
| cloze | Anki-native Cloze adapter | Keep outside generic content/task combinations |

This table is a classification hypothesis, not a removal or migration decision. Internal renderers may remain separate even when public configuration is unified.

## 13. Architecture implications and implementation boundaries

> **ELI5 —** Share the boring plumbing. Keep different learning tasks separate when their answers and rules differ.

A possible implementation boundary is:

~~~mermaid
flowchart LR
    A["Anki Fields"] --> B["Field / Serialization Adapters"]
    B --> C["Normalized Scalar / List / Table"]
    C --> D["Presentation Projection"]
    D --> E["Theme Renderer"]
    C --> F["Task-specific Controller"]
    F --> G["Task-specific Attempt State"]
    G --> H["Task-specific Evaluator"]
    H --> I["Back Result Renderer"]
    E --> J["Generated Anki Card"]
    I --> J
    K["Cloze Adapter"] --> J
~~~

Possible responsibilities:

- **Python configuration layer:** validate references, declared shapes, columns, task pairing, and allowed options. It does not read the user's actual note values.
- **Field/serialization layer:** generate Anki substitutions and, where needed, invoke small delimiter parsers.
- **Normalized data contract:** describe scalar values, list records, and table rows/columns consistently.
- **Presentation layer:** project columns, choose record visibility, and declare automatic ordering.
- **Task runtimes:** own only the interaction and state they require. Read-only content should not need JavaScript.
- **Evaluators:** remain task-specific.
- **Theme assets:** map roles and states to visual composition without taking ownership of task logic.
- **Cloze adapter:** emit Anki's native template operation; no custom cloze engine.

Do not infer that every box must become a new Python package or JavaScript module. The diagram describes responsibilities, not a mandatory file tree.

In particular, Categorize and Sequence should not be merged into a universal Activity Engine. Shared persistence primitives can remain shared, while their answer schemas and evaluators remain distinct.

## 14. Open questions to validate before architecture work

> **ELI5 —** These are the decisions we must settle before changing the code. A good proposal makes uncertainty visible instead of hiding it in configuration defaults.

1. ❓ **Role defaults:** Which roles are necessary initially, and when should Role be inferred rather than explicitly configured?
2. ❓ **Emphasis:** Do we need an explicit prominence override, or are semantic Role defaults enough for the first release?
3. ❓ **Serialization names:** Should current **anki_html** be conceptually renamed to **native**, with **delimited** retained as a structural encoding?
4. ❓ **HTML in delimited records:** Which List/Table cells may contain rich HTML, and what delimiter/escaping contract makes that reliable?
5. ❓ **Column identity:** How are unique keys declared, validated, and kept stable across edits?
6. ❓ **Projection:** Is **fields: ["short", "rich"]** sufficient, or do we need named views/presets for different consumers?
7. ❓ **Presentation modes:** What exactly distinguishes Step, Limit, Expand, and Reveal? Which are presentation policies and which are learner interactions?
8. ❓ **Ordering:** What is the default for source/random/sorted order, and how is randomized Front state restored on Back?
9. ❓ **Collection:** Is Collection a reusable Table View, a temporary convenience component, or a capability that should later be consumed by task patterns?
10. ❓ **Select:** Do we want a first-class Multiple Choice task? If so, define single/multi-select, correct answers, persistence, and evaluation first.
11. ❓ **Assign:** Is the current two-pool many-to-many contract sufficient, and what is the most ergonomic representation for expected relations?
12. ❓ **Answer:** Which validators are needed now (Regex only, or exact/normalized exact as well)? How should prompt selection be restored?
13. ❓ **Cloze:** Should the current Cloze component remain a small explicit adapter, and can the generator validate the required note type or only document it?
14. ❓ **Theme selection:** Where should a theme be selected if it is not part of the card's content JSON — CLI option, build profile, or generator-level default?
15. ❓ **Schema migration:** Which configuration version should carry the new model? Since the project is a POC, should the migration prioritize a clean contract over preserving every old option?
16. ❓ **Source of field metadata:** Should shape/serialization/column schema live once in top-level field_content, or be inferred/declared per consumer? A field should not be parsed differently by two consumers without an explicit reason.

## 15. Suggested validation and delivery sequence

> **ELI5 —** Agree on the rules first, draw the intended cards second, and only then redesign the code.

1. **Validate vocabulary:** agree on Source, Serialization, Shape, Column Schema, Role, Label, Presentation, Task, Evaluation, and Theme boundaries.
2. **Validate data shapes:** use real Anki examples for Scalar, List, and Table, including HTML in a value and delimiters inside content.
3. **Validate Presentation:** draw one List in All and Step, and one Table projected to one, two, and all columns.
4. **Validate task contracts:** draw Front, attempt state, and Back for Reveal, Answer, Assign, and Reorder. Treat Select as a candidate until its product behavior is agreed.
5. **Create the SVG atlas:** one SVG per functional pattern, showing Front, Back, key states, and responsive composition. SVG explains the visual contract; Markdown specifies data and behavior.
6. **Write task/content contracts:** define input, output/attempt state, evaluation, empty state, and failure behavior for each pattern.
7. **Propose the public JSON shape:** check the examples in this document against real card authoring. Remove settings that do not solve a concrete use case.
8. **Only then prepare implementation slices:** first data/presentation foundations, then one content family or task at a time. Do not combine a conceptual rewrite with a broad CSS rewrite.

A phase is validated only when the owner accepts the model and representative SVGs. No code change is authorized by this discussion draft.

## 16. Glossary and references

> **ELI5 —** This glossary keeps the same word from meaning different things in Python, JSON, CSS, and product discussions.

| Term | Definition |
|---|---|
| Source | Physical Anki field or other declared input |
| Serialization | Syntax used to encode structure within a field |
| Shape | Scalar, List, or Table |
| Column schema | Names and value interpretation for Table columns |
| Role | Semantic meaning of content |
| Label | Literal visible heading |
| Emphasis | Visual prominence |
| Presentation | Projection, record visibility, and automatic ordering |
| Task | Learner-facing action pattern |
| Attempt | Saved learner response and required task context |
| Evaluation | Comparison of an attempt with expected data |
| Theme | Visual language for the card |
| Cloze adapter | Bridge to Anki's native cloze template mechanism |

References:

- [Anki Manual — Field Replacements](https://docs.ankiweb.net/manual/templates/fields)
- [Anki Manual — Cloze Deletion](https://docs.ankiweb.net/manual/editing#cloze-deletion)
- [Anki Manual — Adding and Editing Notes](https://docs.ankiweb.net/manual/editing)
- [Current project architecture](../ARCHITECTURE.md)
- [Current implementation status](../STATUS.md)
- [Historical field-content research](UNIVERSAL_CONTENT_MODEL.md)

**Final boundary:** This document proposes a language for discussing the system. It does not settle the final JSON API, component names, CSS structure, or implementation sequence.
