# Component and Data Model — Discussion Draft

> **Status:** Discussion draft for owner review. This is a conceptual proposal, not an accepted API, JSON Schema, implementation plan, or authorization to refactor the generator.

> **ELI5 —** A card is made from data, a way to show that data, and sometimes a task for the learner. This proposal separates those concerns so we do not need a new component every time content looks different.

## 1. Purpose and design principles

> **ELI5 —** We want a small set of building blocks that can describe many cards without turning JSON into a programming language.

The current component set grew incrementally as concrete use cases appeared. That was appropriate for a proof of concept, but similar responsibilities now appear under different names. Definition, Example, and Mnemonic use a shared list renderer; Questions are a Prompt source for Answer Input; Collection displays tabular data but does not ask the learner to choose an answer; Categorize and Sequence remain distinct tasks with their own rules.

The next step should be a **functional model review**, not an immediate code rewrite.

Guiding principles:

1. **One data structure should support multiple meanings.** A list can contain definitions, examples, questions, alternate contexts, or hints.
2. **Meaning is not behavior.** A Role may influence visual defaults, but it must not silently change parsing, persistence, or evaluation.
3. **Presentation is not data shape.** The same table can be shown in full, as a limited number of rows, or as a selected subset.
4. **Automatic transformations are not learner actions.** Selection, random order, and sorting are performed by the program; Reorder is performed by the learner.
5. **Tasks own their answer model.** Assigning relations and reordering items should not be forced into one generic Activity engine.
6. **Theme is visual, not content data.** The visual style is applied through CSS in Anki Styling.
7. **Native Cloze and Randomized Cloze are different responsibilities.** Anki generates Cloze cards; Randomized Cloze selects one of several alternate contexts for the same knowledge and preserves that choice for Back.
8. **Local configuration is part of the model.** CardConfig allows separators and a constrained set of settings to be overridden for an individual note.
9. **No speculative universal engine.** Share parsing and low-level helpers only when their contracts genuinely match.

The intended outcome is a model that is easier to explain, configure, render, test, and extend.

## 2. The model as a whole

> **ELI5 —** First define the field's structure. Then decide which data to show. After that, determine whether the learner needs to do anything.

The proposed conceptual layers are:

| Layer | Question answered | Examples |
|---|---|---|
| Source | Where does the value come from? | Anki note field |
| Shape | How is the logical data organized? | Scalar, List, Table |
| Table schema (profile) | What do the table's rows and columns mean? | Dimensions, Fact, Oriented List |
| Role | What educational function does the content serve? | Focus, Prompt, Recall, Hint, Context |
| Presentation | Which records are visible and how? | All, Limit, Expand, Step, Random one, sort |
| Task / Interaction | What does the learner do? | View, Reveal, Assign, Reorder, Answer |
| Evaluation | How is the response checked? | Regex, selected-ID comparison, relation or order comparison |
| Local overrides | What can one note override? | CardConfig: separators, labels, font size, selection/order |

**Serialization is not a separate public axis.** Shape defines the logical data structure (Scalar, List, Table), while a parser converts the raw field content into that normalized structure. The current parser reads delimited text; a future JSON parser could produce the same Scalar/List/Table structure. Do not expose an input-format setting until there is a real need to support multiple formats side by side. Separators belong to the current text parser and can be overridden through CardConfig.

Theme sits outside the content model. It maps Roles and component states to typography, composition, colors, spacing, and controls. The theme is selected by applying CSS in the Anki note type's Styling field.

~~~mermaid
flowchart TD
    A["Anki note field"] --> B{"Apply Anki Cloze filter?"}
    B -->|Yes| C["Anki: {{cloze:Field}}"]
    B -->|No| D["Original field content"]
    C --> E["Rendered field HTML"]
    D --> E
    E --> F{"What is the field Shape?"}
    F -->|Scalar| G["Read the whole field"]
    F -->|List| H["Parse List records"]
    F -->|Table| I["Parse Table rows and columns"]
    G --> J["Normalized data"]
    H --> J
    I --> J
    J --> K{"Is Randomized Cloze required?"}
    K -->|Yes| L["Select one alternative"]
    L --> M["Persist selected index for Back"]
    K -->|No| N["Ordinary Presentation"]
    M --> O["Show the selected variant"]
    N --> O
    O --> P{"What does the learner do?"}
    P -->|Nothing| Q["View"]
    P -->|Reveal a hint| R["Reveal"]
    P -->|Select or connect| S["Assign: Select / Categorize"]
    P -->|Change order| T["Reorder"]
    P -->|Enter a response| U["Answer"]
    Q --> V["CSS / Theme"]
    R --> V
    S --> V
    T --> V
    U --> V
~~~

CardConfig is not a new data layer or an arbitrary schema override. It is a constrained set of per-note overrides applied before the relevant parser or behavior.

This is a conceptual map, not a one-to-one mapping to Python modules. Randomized Cloze is shown as a list-presentation variant, not as a separate learning task.

## 3. Anki fields, Shape, and CardConfig

> **ELI5 —** Anki fields already support HTML. Shape says whether to read a field as one value, a list, or a table. Separators belong to the field and can be overridden for an individual note.

### 3.1 Anki fields already support HTML

> **ELI5 —** Plain text and HTML markup are content in the same Anki field.

Anki stores field content in an HTML representation. A simple value such as **Hund** and formatted content such as **&lt;b&gt;Hund&lt;/b&gt;** do not require different physical data formats.

Therefore, the future conceptual model should not describe Text and HTML as competing storage formats. Normal Anki field replacement preserves markup; the Anki text: filter intentionally extracts plain text.

Rule for the generator: do not guess the content type from angle brackets. Preserve Anki's native field behavior by default. Use plain-text extraction only when a specific consumer requires it.

Source: [Anki Manual — Field Replacements and HTML Stripping](https://docs.ankiweb.net/manual/templates/fields).

### 3.2 Shape defines the data structure

> **ELI5 —** Instead of two settings called format and shape, one structural setting called Shape is enough.

The proposal keeps three Shapes:

| Shape | Logical structure | Interpretation |
|---|---|---|
| Scalar | One value or whole document | Read the entire field without splitting |
| List | N ordered records | Split the field into records |
| Table | N rows × M columns | Split the field into rows and columns |

Separate public Serialization and input-format settings are unnecessary for now. Shape defines the normalized logical structure; the current text parser converts delimited input into that structure. A future JSON parser can produce the same structure without changing Shape:

- Scalar already means that the field is not split.
- List means that a record parser is used.
- Table means that a row-and-column parser is used.

This is a proposal for the next schema, not a description of current schema v3: the current field_content configuration still requires format. Once the model is accepted, the POC can move to a cleaner contract without the duplicate format property.

### 3.3 Separators belong to the current text parser

> **ELI5 —** Shape says what structure to produce. Separators say how that structure is written in the current text field.

Initial defaults:

| Shape | Default separator |
|---|---|
| Scalar | None |
| List | Vertical bar |
| Table | Newline + vertical bar for rows; tilde for columns |

Separators are parameters of the current text parser for the selected Shape. They can be declared in the template configuration and overridden for an individual note through CardConfig. This is not a separate Serialization setting: the parser receives the text representation and returns normalized Scalar/List/Table data.

### 3.4 Semantic Table schemas

> **ELI5 —** The Table Shape says that data is made of rows and columns. A table profile explains what those rows and columns mean.

For the new public schema, I would prefer a small set of named profiles over a generic builder where authors can freely define the type and purpose of every column.

The candidates you named are:

- **Dimensions**;
- **Fact**;
- **Oriented List**.

Each profile should define a clear contract: the meaning and order of its columns, allowed value types, and any required constraints. But we cannot reliably define the exact structures of these three profiles from their names alone. They should be specified from real data examples rather than invented in advance.

These are not new Shapes: all three remain **Table** in the normalized model. A profile is a semantic schema layered on top of the shared tabular structure. Collection / Matrix can then display such a table without defining its meaning.

### 3.5 Primitive column types in the current implementation

> **ELI5 —** Some operations already need to know whether a value is a number or a boolean rather than ordinary text.

The current implementation uses a few types where they are required:

| Type | Where it is needed |
|---|---|
| text | Default for ordinary content |
| number | Numeric sorting, Sequence positions, and numeric comparisons |
| boolean | Collection selection in balanced and all_correct modes |

These types belong to the normalized model and to the operations that require them. That does not mean the new public schema should expose arbitrary positional type annotations for every table. Prefer having the selected Table profile define its column types.

**Do not infer types from values automatically.** For example, 001 must remain text unless the contract for that column explicitly declares it numeric.

Universal required key/id columns are unnecessary: record identity belongs to the contract of a particular profile or task.

### 3.6 HTML and delimiters: keep the current boundaries

> **ELI5 —** We do not need to invent a complex format with quotes and nested structures in advance. First preserve what the current parsers already handle.

For List, the current parser:

- preserves HTML inside items;
- accounts for HTML tags and quoted tag attributes while looking for separators;
- closes and reopens HTML tags at item boundaries;
- supports backslash escaping for the configured separator and for a literal backslash;
- trims surrounding whitespace and skips empty items.

For Table/Collection, the current tokenizer:

- supports escaping the row separator, column separator, and backslash;
- normalizes line endings and skips blank rows;
- does not parse HTML as structure; Collection cells are rendered as text.

The proposed initial boundary is: **List may contain Anki HTML; Table/Collection cells remain text for now.** Arbitrary HTML in cells is unnecessary. If a real image use case appears, add a dedicated cell value type (for example, image) rather than enabling all HTML. Defer image support for now because there is no concrete media-cell contract yet.

Document and test escaping rules separately for List and Table. In List, a delimiter inside an HTML tag or quoted attribute must not end the item; a delimiter in ordinary text must be escaped. Table does not parse HTML: a string that looks like a tag or attribute remains ordinary text, so any delimiter within it must be escaped. Also test escaping of row/column delimiters and a literal backslash.

### 3.7 Per-note overrides through CardConfig

> **ELI5 —** One template can serve different notes: each note can optionally change a separator or component behavior without creating a new template.

This already exists in the project and should remain part of the model.

The template opts into local configuration:

~~~json
{
  "local_config": {
    "field": "CardConfig"
  }
}
~~~

The CardConfig field stores ordinary JSON with two optional objects:

- **fields** — overrides keyed by Anki field name;
- **components** — behavior overrides keyed by stable component ID.

Example separator overrides:

~~~json
{
  "fields": {
    "Examples": {
      "separator": "~~"
    },
    "Choices": {
      "row_separator": "\n#",
      "column_separator": "::"
    }
  }
}
~~~

The current implementation also supports show_label and Term font_size through fields. Through components it can override Collection selection and Front/Back order independently, as well as Categorize selection.

Important boundaries:

1. CardConfig does not change a field's Shape or turn a Scalar into a Table.
2. Unspecified values inherit from template.json.
3. Invalid JSON or an invalid override must not break the card: template settings remain active and Diagnostics receives a warning.
4. CardConfig is plain JSON text, not HTML.
5. Separator overrides are applied before the corresponding parser runs.

In the future model, separator should apply to every List consumer, while row_separator/column_separator should apply to every Table consumer, not only the current Collection implementation. CardConfig should not become an arbitrary JSON patch for all settings; allowed keys remain constrained and validated.

## 4. Role and Label

> **ELI5 —** Role describes the educational function of a block. Label is the heading text. The visual prominence default comes from Role.

I recommend starting with five Roles:

| Role | Educational function | Typical example |
|---|---|---|
| Focus | The central subject or concept of the card | Term |
| Prompt | A stimulus, question, or task wording | A question before an answer; a sentence with a Cloze deletion |
| Recall | Knowledge the learner is meant to retrieve, or the correct answer | Meaning/definition, revealed Cloze answer |
| Hint | A cue that assists recall without replacing the answer | Hint, Mnemonic |
| Context | Supporting material that illustrates or explains the subject | Example, Rich Content, explanatory matrix |

**Focus** here means the semantic center of the card, not DOM or keyboard focus.

### 4.1 Default Role depends on the element

> **ELI5 —** We should not need to write Role in every JSON block. The component itself can have a sensible default Role.

Suggested defaults:

| Element / component | Default Role |
|---|---|
| Term | Focus |
| Regex Input question / question list | Prompt |
| Definition List | Recall |
| Hint | Hint |
| Mnemonic | Hint |
| Example List | Context |
| Rich Content | Context |
| Collection / Matrix | Context, unless explicitly used as a Prompt option pool |
| Cloze sentence | Prompt; deleted fragments act as Recall targets |

If a component is used in an unusual way, its instance configuration may explicitly override Role. In normal cases Role is inferred from the element type and is not repeated in every record.

This does not mean Role changes the component's function. A Definition List remains a List View even if its Role is overridden.

### 4.2 Role is not Label

> **ELI5 —** The same meaning can have different headings or no visible heading at all.

Label is literal visible text, such as Meaning, In context, or Memory aid. It must not define parsing or behavior. Label can be hidden, replaced, or localized independently of Role.

We will not introduce a separate Emphasis setting. The theme defines typographic hierarchy automatically for Focus, Prompt, Recall, Hint, and Context. A manual weight, primary/secondary switch, or arbitrary numeric prominence scale is unnecessary for now.

Role may affect only visual interpretation and composition. It does not change:

- Shape or parsing rules;
- record count or order;
- attempt-state persistence;
- correctness evaluation.

## 5. Presentation: display, selection, and ordering

> **ELI5 —** Presentation answers “how many items are visible?” and “which items are shown?”. It does not change the meaning of the underlying data.

### 5.1 List display modes

> **ELI5 —** All shows everything, Limit truncates the list, Expand lets the learner open it, and Step shows one item at a time.

| Mode | Behavior | Control |
|---|---|---|
| all | Show every item at once | None |
| limit | Show the first N items; the rest are unavailable in this view | None |
| expand | Initially show N items, then allow the remaining items to be expanded/collapsed | Show more / Show less |
| step | Show one item at a time | Previous / Next and an N / Total counter |

Clarifications:

- For **expand**, the initial number is initial_visible. Component Mode defaults to one. An optional display_limit may cap the total number of items available after expanding.
- **limit** requires a positive count. It is a hard cap, not a hidden list with a Show more button.
- **step** keeps every item in the DOM but only one is visible at a time. Navigation does not wrap.
- **all** is the simplest mode for short content.

This matches the current repeatable renderer. Expand already uses Show more/less; Step controls are placed in the component heading row.

### 5.2 Hint / Reveal is not a list display mode

> **ELI5 —** Step browses peer examples. Reveal progressively uncovers hints that help the learner recall the answer.

Hint is a separate interaction. It starts with a placeholder (for example, ?) and reveals the next level one at a time. The current implementation preserves source order by default; random order is explicitly enabled. The stop behavior ends at the final level; cycle returns to the first level.

Do not conflate:

- Step: move between peer records;
- Expand: disclose more content;
- Reveal: progressively uncover hints/deletions without evaluating an answer.

Randomized Cloze is not Reveal: it selects one alternate context rather than revealing multiple stages.

### 5.3 Matrix / Collection and visible columns

> **ELI5 —** Collection is a useful view for tabular data. It does not have to show every column in every part of the card.

Keep Collection as a useful Table/Matrix View rather than removing it or turning it into a learner task. It is suitable for options, facts, and small structured sets.

All columns are shown by default. Optional show_columns is useful only when there is a reason to hide part of the data. For example, the Choices component shows only the options on Front and also reveals the correctness column on Back. Keep this capability, but do not make it a mandatory abstraction for every table.

### 5.4 Selection, order, and sort are separate operations

> **ELI5 —** First choose which rows belong on the card, then decide in what order to display them.

| Operation | Meaning |
|---|---|
| Selection | Choose a subset of records |
| Order | Change the order of the selected records |
| Sort | Order records by a column value |
| Reorder | Ask the learner to change the order |

For Collection, the current selection modes are all, random, balanced, and all_correct. The balanced and all_correct modes use a Boolean column. Order supports original, random, and column sorting. Number columns are sorted numerically rather than lexicographically.

Collection selection is automatic row sampling for display. It is not learner answer selection and is not Assign.

### 5.5 What exactly is randomized?

> **ELI5 —** Selecting one random record, randomizing the order, and randomizing the context are three different behaviors.

| Behavior | Example | What must be preserved |
|---|---|---|
| Random order | Shuffle every example in a list | Nothing, unless Back must repeat the same order |
| Random subset | Select 4 rows from a Matrix | The selected original row indexes if Back must show the same subset |
| Random prompt | Pick one question from a list for Regex Input | The selected question index and typed answer |
| Randomized Cloze | Pick one alternate wording of the same fact | The selected wording index so Back shows the same variant |

Random order and selecting one item are not equivalent. For Randomized Cloze, the selected wording must remain the same on Front and Back within an attempt.

## 6. Tasks and learner interaction

> **ELI5 —** A Task describes what the learner does. Randomly choosing an example by the program is not itself a Task.

The proposed top-level vocabulary is:

| Pattern | Learner action | Evaluation |
|---|---|---|
| View | Read content; no answer | None |
| Reveal | Progressively uncover hints | None |
| Assign | Select options or connect sources to targets | Compare selected IDs or expected relations |
| Reorder | Move records into a sequence | Compare with canonical order |
| Answer | Enter a response to a prompt | Apply a validator |

### 6.1 View

> **ELI5 —** View shows information but does not ask the learner to submit an answer.

View is passive content display. It may use All, Limit, Expand, Step, random sampling, and sorting. These controls do not turn it into an evaluated exercise.

### 6.2 Reveal

> **ELI5 —** Reveal lets the learner uncover hints in stages without grading an answer.

Reveal is a non-evaluative interaction. The learner advances through a sequence of hints or information levels. The current Hint component is the concrete starting point.

Step and Reveal must not be conflated:

- Step navigates among peer records (for example, Example 1, Example 2, Example 3).
- Reveal uncovers hint levels (for example, ? → partial clue → fuller clue).

Neither requires correctness evaluation.

Randomized Cloze is not Reveal. It selects one context from several alternatives before showing the card.

### 6.3 Select — a restricted Assign profile

> **ELI5 —** Choosing from options can be represented as assigning each option the state “selected”. It is a special case of Assign, not a separate top-level Task.

Select means the learner chooses a subset from one pool of options. In a relation model, this can be represented by assigning each option to an implicit target **selected**. Single-select requires exactly one; multi-select allows a defined cardinality range.

The minimal attempt state is the set of selected option IDs. Evaluation compares it with the expected set and checks the cardinality constraint.

This is an Assign profile with a dedicated selection interface (for example, radio/checkbox-style controls), not categorization with two pools.

Do not confuse this with the current Collection **selection** option. Collection automatically samples source records for display; it is not learner answer selection.

### 6.4 Assign — explicit relations between pools

> **ELI5 —** Assign connects items from one pool to items in another. Categorize is an Assign profile with explicit categories.

Assign is a relation-building pattern:

- there is a source pool;
- there is an explicit target/category pool;
- the learner creates relations between sources and targets;
- expected relations define correctness;
- many-to-many links are allowed when the profile permits them.

The current Categorize component is an Assign profile with two explicit pools. Formally, expected relations can be represented as a subset of the Cartesian product:

**R ⊆ Sources × Targets**

This is not generic graph editing. The initial Categorize contract should preserve its current many-to-many semantics.

### 6.5 Reorder

> **ELI5 —** Reorder asks the learner to rearrange items; it is not automatic sorting.

Reorder means the learner changes the order of records. Current Sequence uses IDs generated from original row indexes and a separate canonical order derived from a numeric position column. A user-provided ID column is not required for every row.

Reorder remains a separate task: its contract and evaluation differ from Assign, even though order can be represented mathematically as an item-to-position mapping.

### 6.6 Answer

> **ELI5 —** Answer asks the learner to enter a response that can be checked.

Answer means the learner enters a response to a Prompt. The task owns:

- an optional Prompt source, often a List of alternative questions;
- prompt-selection behavior;
- a response control (initially text input);
- a validator;
- an attempt record sufficient to restore the same Prompt and response on Back.

Regex Input is one implementation of Answer, not necessarily a permanent top-level component name. Regex is sufficient as the current validator. The chosen question and typed response are already persisted through guarded localStorage.

Randomized Cloze with type-in can reuse the same Answer/Regex model. It does not need a separate task type just for that combination.

## 7. Evaluation and attempt state

> **ELI5 —** Each interactive behavior saves exactly the state needed for Back to restore the same attempt.

For tasks with responses, distinguish:

1. Input contract — what the task accepts.
2. Attempt state — what the learner selected or entered.
3. Evaluation — how the submitted response is compared with expected data.

The current implementation already has several appropriate persistence mechanisms. This is not one universal “randomness memory”:

| Component / behavior | What guarded localStorage stores | What Back restores |
|---|---|---|
| Regex Input / Answer Reveal | Randomly selected question index and typed input | The same question and Regex evaluation result |
| Collection | Original row indexes selected on Front | The same subset; order and visible columns may differ |
| Categorize | Specialized assignment state | The same questions and selected target items |
| Sequence | Ordered row IDs, attempt state, and context | The exact submitted order and its comparison with canonical order |
| Randomized Cloze (proposed) | Index of the selected alternative wording | The same context that appeared on Front |

Additional facts about the current implementation:

- Categorize and Sequence share low-level attempt identity and guarded JSON persistence in attempt_persistence.js. Their answer schemas and evaluators remain distinct.
- Sequence does not require a user-provided ID column. The runtime generates IDs from original row indexes, uses the Number position column for canonical ordering, and stores the submitted order. If source data changes between Front and Back, the context signature prevents restoration of a mismatched attempt.
- Collection stores original row indexes only when it selects a subset. With selection all, no selection state needs to be stored. Front and Back may intentionally use different orders.
- If localStorage is unavailable, components use a limited fallback and/or report a diagnostic; do not promise complete state restoration without storage.

Randomized Cloze should follow the same principle: choose the variant once on Front, store its index, and restore it on Back. Do not call Math.random() independently on both sides.

## 8. Cloze: native behavior and Randomized Cloze

> **ELI5 —** Native Anki Cloze creates cards from deletions. Randomized Cloze additionally chooses one of several alternate phrasings of the same knowledge.

### 8.1 Native Anki Cloze

> **ELI5 —** Anki reads Cloze markers and manages the corresponding card generation itself.

Native mode uses:

- an Anki Cloze note type;
- field markers such as **{{c1::Germany}}**;
- the **{{cloze:Text}}** filter in the card template.

All deletions with one index, such as c1, belong to the same Cloze group. Different indexes, such as c1 and c2, create different Anki cards/review variants. The indexes do not mean successive reveal stages.

### 8.2 Randomized Cloze — random context for one fact

> **ELI5 —** The field contains several sentences with the same meaning. On each review, the card randomly chooses one sentence.

This is the key scenario described in [Expertium — Note Types to Avoid Pattern Matching](https://expertium.github.io/Avoid_Pattern_Matching.html).

Example:

~~~text
The complication is {{c1::pneumonia}} |
Most fatal cases result from {{c1::pneumonia}} |
{{c1::Pneumonia}} is the deadliest complication.
~~~

The knowledge is the same, but the wording changes. This makes it harder to rely on a familiar sentence pattern instead of retrieving the fact.

The published implementation follows this sequence:

1. Anki's Cloze filter transforms the markers into standard Cloze HTML fragments.
2. The template splits that HTML by the alternative separator, usually the vertical bar.
3. Front randomly selects one alternative.
4. The selected alternative index is saved.
5. Back uses that same index and displays the same wording with the answer revealed.

This is **List + Anki Cloze + Random one + persisted attempt context**. It is not a new Shape and it is not Progressive Reveal.

All alternatives must have a consistent Cloze-index pattern. If each variant contains c1 and c2, they must denote the corresponding deletions in every wording. Anki still creates separate Cloze cards for different indexes.

The published example saves the random index and typed answer through localStorage. Our generator should use the project's guarded persistence mechanism rather than copying global rng/cloze keys without card context.

### 8.3 Related variants that should not be conflated

> **ELI5 —** Similar ideas solve different problems. We do not need to combine them into one complicated Cloze Engine.

- **Randomized Cloze with Type-In** uses the same wording selection, but the learner also types an answer. This can reuse the existing Answer and Regex model; it does not need a separate task type.
- **Shuffled Cloze** changes the mapping between Cloze indexes/deletions so the learner does not memorize which answer belongs to which position. This is different randomization from selecting an alternate sentence.
- **Progressive Reveal** opens hints in sequence. It remains a separate Reveal behavior and is not what Randomized Cloze means.

For the first model, it is enough to describe native Cloze and Randomized Cloze. Shuffled Cloze can remain a separate future idea rather than expanding the current contract.

References: [Anki Manual — Cloze Deletion](https://docs.ankiweb.net/manual/editing#cloze-deletion), [Anki Manual — Field Replacements](https://docs.ankiweb.net/manual/templates/fields), [Expertium — Note Types to Avoid Pattern Matching](https://expertium.github.io/Avoid_Pattern_Matching.html), and the [Randomized Cloze implementation](https://github.com/Vilhelm-Ian/Interactive_And_Randomize_Anki_Note_Types).

## 9. Theme boundary

> **ELI5 —** The model describes the card's meaning and behavior. The visual theme is selected through the CSS applied in the Anki note type's Styling field.

Theme is not note content and should not be stored in per-note JSON.

The theme owns:

- color palette and Light/Night mappings;
- font families, typographic scale, and line height;
- spacing, widths, alignment, and responsive composition;
- dividers, surfaces, radii, and shadows;
- focus, active, selected, disabled, correct, and incorrect states;
- typographic mapping of the Roles Focus, Prompt, Recall, Hint, and Context.

Theme selection happens by applying the desired CSS to the card in Anki's Styling field. The generator may prepare a CSS bundle, but the user-facing data model should not contain a theme property or select a theme per note.

Role is a semantic signal for CSS, not a color or font setting. The same role may look entirely different in Editorial and a future Retro/Brutalist theme.

## 10. Approximate JSON model — simple to complex

> **ELI5 —** The examples show what a future configuration could look like. They are teaching sketches, not valid configurations for the current generator.

Exact property names, nesting, and schema version remain open. The examples illustrate conceptual boundaries, not an approved API.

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
      "role": "focus"
    }
  ],
  "back": []
}
~~~

Term defaults to Role Focus. In normal configurations, Role does not need to be written explicitly.

### 10.2 List with default Roles

> **ELI5 —** Definition, Example, and Mnemonic use the same List structure but receive different default Roles.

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
      "presentation": { "mode": "step" }
    },
    {
      "kind": "content",
      "source": { "field": "Examples" },
      "presentation": { "mode": "expand", "initial_visible": 1 }
    },
    {
      "kind": "content",
      "source": { "field": "Mnemonics" },
      "presentation": { "mode": "expand", "initial_visible": 1 }
    }
  ]
}
~~~

Role is inferred from the component: Definition → Recall, Example → Context, Mnemonic → Hint. The List separator is declared at field level and may be overridden through CardConfig.

### 10.3 Generic Table shape without a profile (current implementation)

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
      "presentation": {
        "show_columns": ["column2", "column3"],
        "mode": "all"
      }
    }
  ]
}
~~~

This example illustrates the current generic Table shape without additional metadata: columns are named column1, column2, column3, and values default to text. In the final public schema, a concrete Table profile should define column meanings and types. show_columns remains a separate optional presentation setting; when absent, every column is shown.

### 10.4 Answer task with a question list

> **ELI5 —** Choose one Prompt from a list, collect the learner's response, and check it.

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
      "role": "focus"
    }
  ]
}
~~~

Regex remains sufficient as the validator for current needs. The selected Prompt and typed response are restored through guarded localStorage.

### 10.5 Assign: Categorize profile

> **ELI5 —** The learner links source items to explicit categories; expected relations describe the correct links.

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
        "shape": "table"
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

This is an Assign profile with two pools and many-to-many relations. Within this profile, the first relation-table column means source and the second means target. A universal required schema for every table is unnecessary.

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
      "expected_selected": {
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

No explicit category pool is required: the learner forms a selected subset. Single-select sets min/max to one; multi-select permits more than one ID. The exact properties in this sketch are illustrative.

### 10.7 Reorder task over a Table

> **ELI5 —** The learner moves table records into the expected order; a numeric column defines the canonical order.

~~~json
{
  "field_content": {
    "Clauses": {
      "shape": "table",
      "columns": [
        { "name": "position", "type": "number" },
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
      "position_column": "position",
      "value_column": "clause"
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

Number is needed for numeric ordering. The runtime can generate temporary row IDs from their original indexes; a dedicated ID column is not required.

### 10.8 Native Anki Cloze adapter

> **ELI5 —** In native mode, Anki generates Cloze cards from the markers itself.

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

The note uses an Anki Cloze note type. The generator is responsible for the correct Anki replacement, not for reimplementing card generation.

### 10.9 Randomized Cloze: one random wording

> **ELI5 —** A List contains several alternate wordings of the same knowledge. Front chooses one, and Back restores that same wording.

~~~json
{
  "field_content": {
    "ClozeVariants": {
      "shape": "list"
    }
  },
  "front": [
    {
      "kind": "content",
      "id": "randomized-cloze",
      "source": { "field": "ClozeVariants" },
      "role": "prompt",
      "render": "anki_cloze",
      "presentation": {
        "select": "random_one",
        "restore_on": "back"
      }
    }
  ],
  "back": [
    {
      "kind": "content",
      "id": "randomized-cloze",
      "source": { "field": "ClozeVariants" },
      "role": "prompt",
      "render": "anki_cloze",
      "presentation": {
        "select": "restore"
      }
    }
  ]
}
~~~

The field contains alternate wordings, for example: The complication is {{c1::pneumonia}} | Most fatal cases result from {{c1::pneumonia}}. Anki processes the Cloze markers, the List parser splits the alternatives, Front chooses one and saves its index. Back does not choose again; it restores the same variant.

When several Cloze groups are used, their indexes must correspond across every alternative: c1 in one wording represents the same target as c1 in the others. c1 and c2 remain separate native Anki Cloze cards, not Reveal steps.

This is a conceptual combination of List, Anki Cloze rendering, Random one, and attempt state — not a new Shape or Reveal. Exact property names are illustrative.

## 11. How to choose a building block

> **ELI5 —** Start with the data structure, then ask what the generator should show and what the learner should do.

~~~mermaid
flowchart TD
    A["Start with an Anki field"] --> B{"What is the Shape?"}
    B -->|One value| C["Scalar"]
    B -->|Set of records| D["List"]
    B -->|Rows and columns| E["Table"]
    C --> F["Presentation / Role"]
    D --> G{"Choose one alternate context at random?"}
    G -->|Yes, Cloze variants| H["Randomized Cloze: random_one + persisted index"]
    G -->|No| F
    E --> F
    H --> I["Render with Anki Cloze"]
    I --> J["Front / Back use the same selected wording"]
    F --> K{"What does the learner do?"}
    J --> K
    K -->|Nothing| L["View"]
    K -->|Uncover hints| M["Reveal"]
    K -->|Select or connect| N["Assign: Select / Categorize"]
    K -->|Change item order| O["Reorder"]
    K -->|Enter a response| P["Answer"]
~~~

A useful diagnostic is:

- If only the **educational function** changes, consider a Role.
- If only the visible heading changes, use a Label.
- If only the number of visible records changes, use All / Limit / Expand / Step.
- If one alternate wording of the same knowledge must be selected, use List + Randomized Cloze; this is not Reveal and not a new Task.
- If only the visible set of columns changes, use optional show_columns; without it, show all columns.
- If the learner's action or saved answer model changes, it may be a different Task or Task profile.
- If only the visual language changes, change CSS in Anki Styling, not the content JSON.
- If one note needs a different separator, use CardConfig rather than a new Shape.

## 12. Mapping the current components to the proposed model

> **ELI5 —** We are not throwing away the current implementation. We are asking what job each current piece should have in the new vocabulary.

| Current component | Proposed conceptual home | Initial recommendation |
|---|---|---|
| term | Scalar Content View, role Focus | Keep its semantic status as the card's main subject |
| definition_list | List Content View, role Recall | Candidate to merge at public-config level with other lists |
| example_list | List Content View, role Context | Candidate to merge at public-config level |
| mnemonic | List Content View, role Hint | Candidate to merge at public-config level |
| rich_content | Native field/document View, role Context | Keep as a renderer for a complete Anki field |
| hint | Reveal interaction, role Hint | Keep as distinct behavior; do not conflate with Step |
| regex_input + answer_reveal | Answer + Prompt source | Keep Regex as the sufficient current validator |
| categorize + categorize_reveal | Assign: Categorize profile | Preserve the many-to-many contract |
| sequence + sequence_reveal | Reorder | Preserve the separate ordering and evaluation model |
| collection | Table/Matrix View | Keep; Selection, Order, and optional column projection remain separate operations |
| cloze | Native Anki Cloze + Randomized Cloze presentation pattern | Native card generation remains separate; random alternate selection is List + saved index |

This table is a classification hypothesis, not a removal or migration decision. Internal renderers may remain separate even when public configuration is unified.

Select is not a separate top-level Task here: it is an Assign profile. The selection interface and categorization interface may differ.

## 13. Architecture implications and implementation boundaries

> **ELI5 —** Share data and boring infrastructure where they genuinely match. Different learner actions and different restoration rules should remain explicit.

A possible implementation boundary is:

~~~mermaid
flowchart LR
    A["Anki Fields"] --> B["Shape-aware parsing"]
    B --> C["Normalized Scalar / List / Table"]
    C --> D["Presentation / Role"]
    D --> E["Theme CSS in Anki Styling"]
    C --> F["Task-specific runtime"]
    F --> G["Attempt state"]
    G --> H["Task-specific evaluation"]
    H --> I["Back result"]
    E --> J["Generated Anki Card"]
    I --> J
    K["Anki Cloze filter"] --> L["Rendered Cloze HTML"]
    L --> M["Randomized Cloze selector"]
    M --> G
~~~

Possible responsibilities:

- **Python configuration layer:** validate field references, Shape, selected Table profiles, local configuration, task pairing, and allowed options. It does not read the user's actual note values.
- **Field/Shape layer:** generate Anki replacements and invoke Scalar/List/Table parsers. A separate public Serialization axis is not needed.
- **CardConfig resolver:** merge template defaults with allowed per-note overrides before parsing the field. It does not change Shape or become an arbitrary JSON patch.
- **Normalized data contract:** describe scalar values, list records, and table rows/columns consistently.
- **Presentation layer:** manage All/Limit/Expand/Step, subset or random_one selection, optional column visibility, and sorting.
- **Randomized Cloze selector:** choose one List alternative on Front and persist its index; Back restores the same variant. This is a small selection/restoration mechanism, not a separate Task Engine.
- **Task runtimes:** own only the interaction and state they require. Read-only content should not need JavaScript.
- **Assign profiles:** may share a selected-relation model, but Select and Categorize keep different controls and constraints.
- **Reorder runtime:** keeps its own submitted-order contract and comparison against numeric canonical position.
- **Evaluators:** remain specialized to the semantics of each task or profile.
- **Theme assets:** map Roles and states to visual composition through CSS applied in Anki Styling.
- **Cloze adapter:** emits Anki's native replacement. The generator should not reimplement Cloze card generation.

Do not infer that every box must become a new Python package or JavaScript module. The diagram describes responsibilities, not a mandatory file tree.

Do not merge Categorize, Select, and Sequence into a universal Activity Engine just because their answers can be represented with relations or indexes. Shared infrastructure is useful where it removes real duplication; different invariants and learner actions should remain explicit.

## 14. Remaining questions before architecture work

> **ELI5 —** The main model boundaries can now be stated. Only technical questions remain that genuinely need a prototype or validation.

1. ❓ **Table profile contracts:** Define the real structures of Dimensions, Fact, and Oriented List: column meanings, types, required fields, and constraints. The names alone are not enough to fix the JSON contract.
2. ❓ **Grammar:** Document and test the existing List and Table escaping rules, including delimiters in List HTML attributes and in ordinary text.

Decisions already reflected in this model:

- Default Role depends on component; the initial set is Focus, Prompt, Recall, Hint, Context.
- A separate Emphasis setting is not introduced.
- Shape defines the normalized logical structure; no separate public Serialization/input-format axis is introduced. The current text parser can later be complemented by a JSON parser with the same output structure.
- Separators belong to the current text parser, are configured per field, and can be overridden through CardConfig.
- The new schema should prefer a few named Table profiles (Dimensions, Fact, Oriented List) over arbitrary per-column metadata; their exact contracts still need to be defined.
- Number and Boolean remain primitive types in the current normalized model where Collection and Sequence require them; types are not inferred automatically.
- Table cells remain text. Image support may be added later as a dedicated cell value type, without enabling arbitrary HTML.
- The user has already tested Randomized Cloze with localStorage in working cards; a separate prototype and client-compatibility check are no longer open blockers.
- No universal required Row ID is introduced.
- Collection remains a useful Matrix/Table View; show_columns is optional and shows every column by default.
- Select remains an Assign profile; Categorize preserves its current many-to-many model; Reorder remains a separate task.
- Regex is sufficient as the Answer validator for current needs.
- Theme is selected by applying CSS in Anki Styling, not by per-note JSON.
- For the next breaking redesign, the POC can use a clean schema v4 after the model is accepted; schema v3 remains unchanged for now.

## 15. Suggested validation and delivery sequence

> **ELI5 —** Agree on the model and verify existing contracts first. Then draw the cards, and only after that change the code.

1. **Validate vocabulary:** agree on Source, Shape, Table profile, Role, Label, Presentation, Task, Evaluation, CardConfig, and Theme. Do not introduce Serialization/input format as a separate public axis.
2. **Validate real Shapes and parsers:** Scalar, List, and Table; cover current escaping rules with tests, check HTML inside List, and keep Table cells text-only. For List, test delimiters in HTML attributes and ordinary text; for Table, test escaping delimiters in ordinary text.
3. **Validate CardConfig:** test one template-level separator and one per-note override; do the same for Table row/column separators. Confirm empty or invalid CardConfig returns to template defaults.
4. **Define Table profiles:** use real data to specify Dimensions, Fact, and Oriented List; their columns and types must follow concrete contracts, not a generic system of arbitrary annotations.
5. **Validate Presentation:** All, Limit, Expand, and Step on short and long Lists; test Hint Reveal separately; test Matrix with optional column projection.
6. **Validate state restoration:** recheck the known localStorage paths for Regex Input, Collection, Categorize, and Sequence. Do not collapse them into one unproven generic behavior. Randomized Cloze with localStorage has already been manually tested by the user.
7. **Preserve the path to JSON:** define the parser boundary so a future JSON parser produces the same normalized Scalar/List/Table structures. Do not add JSON input to the current implementation without a concrete use case.
8. **Create the SVG atlas:** Front, Back, key states, and narrow composition for View/Reveal, Matrix, Assign Select/Categorize, Reorder, Answer, and Randomized Cloze.
9. **Write contracts:** define input, output/attempt state, evaluation, empty state, and failure behavior for each interactive pattern.
10. **Propose the public JSON shape:** check the examples in this document against real card-authoring scenarios. Remove settings that do not solve a concrete use case.
11. **Only then prepare implementation slices:** first data/Presentation/CardConfig foundations, then one content family or task profile at a time. Do not combine a conceptual rewrite with a broad CSS rewrite.

A phase is validated only when the owner accepts the model and representative SVGs. No code change is authorized by this discussion draft.

## 16. Glossary and references

> **ELI5 —** This glossary keeps the same word from meaning different things in Python, JSON, CSS, and product discussions.

| Term | Definition |
|---|---|
| Source | Physical Anki field or other declared input |
| Shape | Scalar, List, or Table; the normalized logical data structure |
| Table profile | Semantic contract for table columns and values; candidates: Dimensions, Fact, Oriented List |
| Parser | Converts raw text or future JSON input into the normalized Shape |
| Role | Educational function of content: Focus, Prompt, Recall, Hint, or Context |
| Label | Literal visible heading |
| Presentation | Data visibility, sampling, ordering, and projection |
| Task | Learner-facing action pattern |
| Assign profile | Relation-building variant: Select or Categorize |
| Attempt | Saved learner action and required context |
| Evaluation | Comparison of an attempt with expected data |
| CardConfig | Constrained per-note overrides stored in an Anki field |
| Theme | Visual language selected through CSS in Anki Styling |
| Anki Cloze | Native Cloze markers and Anki card generation |
| Randomized Cloze | List of alternate wordings + random selection of one with Back restoration |
| Reveal | Stepwise uncovering of hints without evaluation |

References:

- [Anki Manual — Field Replacements](https://docs.ankiweb.net/manual/templates/fields)
- [Anki Manual — Cloze Deletion](https://docs.ankiweb.net/manual/editing#cloze-deletion)
- [Expertium — Note Types to Avoid Pattern Matching](https://expertium.github.io/Avoid_Pattern_Matching.html)
- [Randomized Cloze implementation](https://github.com/Vilhelm-Ian/Interactive_And_Randomize_Anki_Note_Types)
- [Anki Manual — Adding and Editing Notes](https://docs.ankiweb.net/manual/editing)
- [Current project architecture](../ARCHITECTURE.md)
- [Current implementation status](../STATUS.md)
- [Historical field-content research](UNIVERSAL_CONTENT_MODEL.md)

**Final boundary:** This document proposes a language for discussing the system. It does not settle the final JSON API, component names, CSS structure, or implementation sequence.
