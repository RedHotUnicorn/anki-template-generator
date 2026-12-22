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

### 2.1 JSON root structure and schema versions

> **ELI5 —** Every configuration file must say which rules should read it, what it is called, and what belongs on Front and Back.

It is important to distinguish the **current Component Mode v3 contract** from the **proposed breaking redesign v4**.

#### What the current schema v3 requires

The repository currently defines `COMPONENT_SCHEMA_VERSION = 3`. For Component Mode, `schema_version` is required and must be the integer `3`. This is separate from Custom HTML Mode, which has its own `SCHEMA_VERSION = 1`.

The minimal v3 root object is:

~~~json
{
  "schema_version": 3,
  "name": "Example",
  "front": [],
  "back": []
}
~~~

The following v3 root fields are required:

- `schema_version` — exactly `3`;
- `name` — a non-empty name, also used as the output directory name;
- `front` and `back` — independent component arrays. Either array may be empty.

Optional v3 root fields:

| Field | Purpose |
|---|---|
| `mode` | May be omitted; when present, it must be `"component"` |
| `theme` | Only `"editorial"` is currently supported; Editorial is the default |
| `field_content` | Field format, Shape, and parser declarations |
| `header` | Additional card metadata |
| `interaction` | Keyboard bindings, User Actions, and debug |
| `javascript` | Path to custom JavaScript, relative to template.json |
| `local_config` | An Anki field that stores CardConfig |

The `fields` property is explicitly rejected by the v3 validator. Anki field names are inferred from component references, Header, and local_config.

The current `field_content` structure is stricter than the simplified v4 examples:

- `format` is required: `anki_html` or `delimited`;
- `shape` is required: `single`, `document`, `list`, or `table`;
- `anki_html` supports only `single` and `document`;
- delimited List requires `separator`;
- delimited Table requires a `columns` array with at least two columns; each column needs a unique `name`, while `type` defaults to `text` and may be `text`, `boolean`, or `number`;
- Table separators default to `row_separator: "\\n|"` and `column_separator: "~"`.

V3 components use the `type` discriminator and the current registry, for example `term`, `collection`, `categorize`, and `sequence`. The `front` and `back` arrays are independent compositions; components are not copied from one side to the other automatically.

#### Target root contract for v4

I recommend keeping the recognizable root structure but increasing the version to **`schema_version: 4`**, because Shape, field_content, and the component model are changing.

~~~json
{
  "schema_version": 4,
  "name": "Vocabulary Starter",
  "local_config": {
    "field": "CardConfig"
  },
  "field_content": {},
  "header": {},
  "interaction": {},
  "javascript": "javascript.js",
  "front": [],
  "back": []
}
~~~

In this skeleton, `local_config`, `field_content`, `header`, `interaction`, and `javascript` are shown as optional capabilities. `name`, `front`, `back`, and `schema_version` are required. `mode` can remain optional because the file itself already represents Component Mode.

Proposed changes from v3:

| Current v3 | Proposed v4 |
|---|---|
| `schema_version: 3` | `schema_version: 4` |
| Components use `type` | Unified nodes use `kind` (as in the conceptual examples) |
| `format` + `shape` | `shape` only: Scalar, List, or Table |
| `single` / `document` | Collapse into Scalar |
| Arbitrary Collection `columns` array | Semantic Table contracts; Collection compatibility still needs a decision |
| `theme: "editorial"` | Omit from the content model; CSS remains applied in Anki Styling |

This is a **breaking change**, not a backward-compatible minor edit. The `schema_version: 4` examples below describe the target model and must not be passed to the current v3 validator. Example 10.3 intentionally shows a real v3 configuration for comparison.

**Important unresolved point:** current Collection supports generic tables with named text/boolean/number columns. If v4 keeps only Dimensions, Fact, and Oriented List, we must decide how Collection displays arbitrary Matrix structures and how Select's Boolean/Text options are represented. We must not silently assume that the three profiles replace all current Collection functionality.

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

### 3.4 Semantic Table profiles

> **ELI5 —** Table always means rows and columns. A profile defines what those columns mean and which rules they must satisfy.

For the new model, I recommend three core Table profiles. These are not three different Shapes; they are three predefined contracts over the shared Table structure:

| Profile | Row structure | Purpose |
|---|---|---|
| **Dimensions** | **ID ~ short ~ long** | Lookup of IDs and their display representations |
| **Fact** | **ID1 ~ ID2** | A relationship between two dimensions |
| **Oriented List** | **Number ~ Text** | An ordered sequence of items |

#### Dimensions

> **ELI5 —** Each entity has a stable ID, a short label, and optionally a fuller representation.

~~~text
| berlin ~ Berlin ~ <img src="berlin.png" alt="Berlin">
| munich ~ Munich ~ Munich — capital of Bavaria
| paris ~ Paris
~~~

Contract:

- **ID** is a required stable identifier and must be unique within one dimension.
- **short** is a required compact label and accessible text fallback.
- **long** is an optional extended representation. When absent or empty, short is used.
- The same ID cannot have conflicting short/long values. Exact duplicate records are ignored.
- When Fact or Distractors reference this dimension, every referenced ID must exist in Dimensions.

The current Activity implementation already accepts two or three cells. The third cell is named rich in the code: it is trusted Anki HTML content that Activity renders instead of short. Short remains available as the accessible label and fallback. Therefore, long may contain plain text or a constrained rich fragment, for example an img tag referring to a file already in Anki media.

This is a narrow exception for Dimensions. It **does not** mean arbitrary Collection/Matrix cells start executing HTML. In the new schema, I recommend naming the third value long while preserving the existing rich-display capability for this profile.

The first two ~ separators are structural; any further ~ characters belong to long. This matches the current parser's two-split limit.

#### Fact

> **ELI5 —** Each row states that one entity is related to another.

~~~text
| berlin ~ germany
| berlin ~ europe
| munich ~ germany
| munich ~ bavaria
| munich ~ europe
~~~

Contract:

- The first column is **ID1 / Source ID**; the second is **ID2 / Target ID**.
- Both cells are required and contain IDs, not display labels.
- Each row describes one relationship. IDs may appear in multiple rows: the model supports many-to-many relations.
- An exact duplicate relation does not add another relationship.
- If Source or Target has a connected Dimensions table, the ID must resolve through that lookup. Without a lookup, the ID value is also used as display text.
- A row must contain exactly two cells. An extra unescaped ~ makes the row invalid.

**Fact alone defines the correct relationships in Categorize.** Dimensions supply labels but do not create relations.

#### Oriented List

> **ELI5 —** The number gives an item's correct position; the text is what the learner sees.

~~~text
| 1 ~ FROM
| 2 ~ WHERE
| 3 ~ GROUP BY
| 4 ~ SELECT
~~~

Contract:

- The first column is a finite numeric **position**.
- The second column is a required non-empty text **value**.
- Positions must be finite and unique. They do not have to start at 1 or be consecutive.
- Source rows may appear in any order; canonical order is numeric position ascending.
- A separate ID column is unnecessary: runtime may generate a temporary ID from the source row index.
- For Sequence, this is a dedicated ordering contract, not a kind of Fact or Collection selection.

With two columns, the first ~ separates position and value; subsequent ~ characters belong to the value. This matches the current Sequence parser.

#### Distractors are a separate pool, not a Fact profile

> **ELI5 —** A distractor adds an option to the shared answer pool, but does not say that the option is related to a particular question.

~~~text
| spain
| portugal
| netherlands
~~~

Distractors are a separate one-column field, not additional Fact rows:

- Source and Target may each have an independent Distractors field.
- If that side has a connected Dimensions table, Distractors contain IDs that must resolve through it.
- Without Dimensions, the value is both the ID and its display text.
- This is a shared additional candidate pool for that side, not a list of wrong answers for each individual Source.
- In the selected direction, Distractors are added to the answer/group pool only when that side is the answer side. If that side becomes the question/item side, its distractors do not create extra questions.
- A Distractor does not create a correct relation. Correct relations still come only from Fact.
- If an ID is already present in Fact, it is not added to the pool a second time and is not globally marked “wrong”: it may be correct for one question and an extra for another.

Therefore, do not encode Distractors as a Boolean column inside Fact. They are different data concepts: a candidate pool versus expected relations.

Collection / Matrix remains a separate way to display tabular data. It does not change profile semantics or turn them into learner tasks.

### 3.5 Boolean and the correct-option key in Select

> **ELI5 —** In a simple Select, each option knows whether it is correct. In Categorize, correctness depends on the relation to a particular question.

For a simple Select, your proposed format works:

~~~text
| true ~ opt1
| false ~ opt2
| false ~ opt3
~~~

The fixed input contract is:

| Column | Type | Meaning |
|---|---|---|
| 1 | boolean | true means correct; false means incorrect |
| 2 | text | The option label shown to the learner |

In the proposed Select contract, all rows marked true form the set of correct options; rows marked false are incorrect options for that same question. Option text is required and must be unique within the field because there is no separate ID column. The number of true rows must fit the task's cardinality: single-select requires exactly one true row, while multi-select permits several. The min/max values constrain how many options the learner may select; if the correct set does not fit those bounds, the task data is contradictory. This simple case does not need a separate expected_selected field.

This is a **proposed task-specific Select input contract**, not a description of an already implemented Select component and not a fourth general-purpose Table profile. Boolean itself remains a shared primitive type. The current Collection parser already accepts true and false case-insensitively for Boolean columns.

Do not confuse it with Collection.selection.mode all_correct: there Boolean controls automatic row sampling for display. It does not evaluate a learner's selection.

#### Why Select Boolean does not replace Categorize Distractors

> **ELI5 —** The same category may be correct for one question and wrong for another.

In simple Select, an option's correctness does not depend on context: opt1 is correct and opt2 is incorrect for that question. Boolean is appropriate.

In Categorize, correctness belongs to a **Source → Target** pair. For example, Europe is a correct category for Berlin and Munich, while Bavaria is correct for Munich but would be an extra selection for Berlin. A category cannot be given one global true/false label.

In other words:

- **Select:** a Boolean value on each option is the answer key for that question.
- **Categorize:** Fact stores correct relations; Distractors adds extra IDs to the candidate pool. Correctness is evaluated relative to the current Source.

### 3.6 HTML and delimiter grammar in the current parsers

> **ELI5 —** List and Table use similar separator characters, but parse them differently. The key distinction is that List understands HTML tag boundaries; Table does not.

#### List

> **ELI5 —** In a list, a separator ends an item. Prefix it with a backslash to keep it inside ordinary text.

List defaults to the vertical bar; the separator can be configured per field and overridden through CardConfig.

- An unescaped separator in text content ends the current item.
- A backslash before the separator makes it a literal character inside the item.
- Two backslashes become one literal backslash.
- An unrecognized escape sequence preserves the backslash as an ordinary character.
- Whitespace around each item is trimmed; empty items are skipped.
- Each item is treated as trusted Anki HTML content. Plain text is also valid.
- The scanner recognizes HTML tags, comments, and quoted attribute values. A separator inside a quoted attribute does not split the item.
- A separator in an HTML element's text content is still structural unless escaped.
- When a separator occurs inside an open HTML element, the renderer closes open tags at the end of the previous item and reopens them for the next one.

Examples with the vertical bar as the separator:

~~~text
Alpha\|Beta | Gamma
~~~

The result is two items: Alpha|Beta and Gamma.

~~~html
<img src="map.png" alt="A|B"> | Next
~~~

The | inside alt does not split the item because it is inside a quoted HTML attribute. The final | between the tag and Next separates the items.

~~~html
<strong>A\|B</strong> | Next
~~~

Here A|B remains one text value because it is escaped. Without the backslash, the separator inside text content splits the value into two items; the open strong tag is closed and reopened at the boundary.

This is a list-splitting scanner, not a full HTML parser or sanitizer. Do not put untrusted user-authored HTML into these fields.

#### Table

> **ELI5 —** In a table, row and column separators are always structural. Quotes and HTML do not protect them; use a backslash.

Defaults:

- row separator: newline + vertical bar (configured as newline + pipe);
- column separator: tilde.

Rules:

- The initial vertical-bar marker for the first row may be stripped by the tokenizer; subsequent rows begin with the row separator.
- A backslash before the column separator preserves that literal separator inside a cell.
- A backslash immediately before the exact row separator preserves that row separator inside a cell.
- Two backslashes preserve one literal backslash.
- An unrecognized escape sequence preserves the backslash.
- Whitespace around each cell is trimmed; blank rows are skipped.
- The Table parser does not inspect HTML or quotes. For example, an HTML-looking value with alt="A~B" still contains a structural tilde; in an ordinary Table cell, escape it. Collection renders cell contents as text and does not execute HTML.

The split limit depends on the profile:

| Contract | Structural column separators | What happens after that |
|---|---:|---|
| Dimensions | First two | Further tildes remain part of long |
| Fact | All; the row must produce exactly two cells | An extra unescaped tilde makes the row invalid |
| Oriented List | First one for a two-column record | Further tildes remain part of value |
| Distractors | No column separator | Tilde is an ordinary character |
| Collection | All | Escape a tilde when it belongs to the cell value |

Collection, Activity, and Sequence currently have separate table parsing call sites/interpretations, even though they follow a compatible escaping principle. They should not be described as one shared parser implementation. The current Activity/Sequence tokenizer normalizes CRLF/CR to LF and skips blank rows. User data should preserve the configured separators and be checked after any CardConfig override.

**Main rule:** quoted HTML attributes protect delimiters in List, but not in Table. Do not transfer one parser's escaping assumptions to the other.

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

> **ELI5 —** The examples below compare a real v3 configuration with target v4 configurations. Every complete example states its schema version.

Example 10.3 is a real v3 slice. Examples 10.1–10.2 and 10.4–10.9 illustrate the proposed breaking redesign v4. The CardConfig examples earlier in the document are contents of a dedicated Anki field, not complete template.json files. Exact v4 property names remain proposals, not an accepted API.

### 10.1 Scalar content

> **ELI5 —** Show one value from one Anki field.

~~~json
{
  "schema_version": 4,
  "name": "Simple vocabulary",
  "field_content": {
    "Term": { "shape": "scalar" }
  },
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
  "schema_version": 4,
  "name": "Vocabulary lists",
  "front": [],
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

### 10.3 Current Collection Table in schema v3

> **ELI5 —** In current v3, Collection cannot read a Table without a column declaration: column names and types are declared in field_content.

~~~json
{
  "schema_version": 3,
  "name": "Structured Choices (v3)",
  "field_content": {
    "Choices": {
      "format": "delimited",
      "shape": "table",
      "row_separator": "\\n|",
      "column_separator": "~",
      "columns": [
        { "name": "correct", "type": "boolean" },
        { "name": "value", "type": "text" }
      ]
    }
  },
  "front": [
    {
      "type": "collection",
      "id": "choices",
      "field": "Choices",
      "selection": { "mode": "balanced", "count": 5 },
      "show_columns": ["value"],
      "order": "random",
      "display": { "mode": "all" }
    }
  ],
  "back": [
    {
      "type": "collection",
      "id": "choices",
      "field": "Choices",
      "selection": { "mode": "balanced", "count": 5 },
      "show_columns": ["correct", "value"],
      "order": "original",
      "display": { "mode": "all" }
    }
  ]
}
~~~

This is intentionally a real v3 example: Collection requires the `columns` array, `format: "delimited"`, and `shape: "table"`; components use `type`, not `kind`. The Boolean column is used by the Selection Engine's balanced mode; it is not an answer key for evaluating a learner's response.

For v4, we cannot simply delete `columns` and leave `shape: "table"`: the current validator would reject that configuration, and the new model has not yet decided how to represent arbitrary Matrix tables without a generic column builder. That is a separate Collection decision, not a reason to describe the old example as a supported metadata-free generic Table.

### 10.4 Answer task with a question list

> **ELI5 —** Choose one Prompt from a list, collect the learner's response, and check it.

~~~json
{
  "schema_version": 4,
  "name": "Question and Answer",
  "field_content": {
    "Questions": { "shape": "list" },
    "AnswerRegex": { "shape": "scalar" },
    "Term": { "shape": "scalar" }
  },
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
  "schema_version": 4,
  "name": "City Categorization",
  "field_content": {
    "Cities": { "shape": "table", "profile": "dimensions" },
    "Categories": { "shape": "table", "profile": "dimensions" },
    "CityCategoryRelations": { "shape": "table", "profile": "fact" },
    "CategoryDistractors": { "shape": "list" }
  },
  "front": [
    {
      "kind": "task",
      "task": "assign",
      "mode": "categorize",
      "id": "city-categories",
      "source_pool": { "field": "Cities" },
      "target_pool": { "field": "Categories" },
      "expected_relations": {
        "field": "CityCategoryRelations"
      },
      "distractors": {
        "target": { "field": "CategoryDistractors" }
      },
      "direction": "source_to_target",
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

This is an Assign profile with two pools and many-to-many relations. In this profile, the first Fact column is Source ID and the second is Target ID. Source/Target pools use the Dimensions profile; additional Distractors are separate one-column fields and do not create relations.

### 10.6 Assign: Select profile

> **ELI5 —** Choosing from one pool is Assign with an implicit selected target and a limit on how many items may be selected.

~~~json
{
  "schema_version": 4,
  "name": "City Select",
  "field_content": {
    "CityOptions": {
      "shape": "table",
      "contract": "select_options"
    }
  },
  "front": [
    {
      "kind": "task",
      "task": "assign",
      "mode": "select",
      "id": "capital-choice",
      "options": { "field": "CityOptions" },
      "cardinality": {
        "min": 1,
        "max": 1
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

No separate category pool is required: the learner forms a selected subset from one option pool. For the Select field CityOptions, the first Table column is the Boolean correctness key and the second is option text; rows marked true form the expected set. `contract: "select_options"` is a provisional name for a task-specific contract, not another general-purpose Table profile. Single-select sets min/max to one; multi-select permits several correct options. The JSON properties are illustrative.

### 10.7 Reorder task over a Table

> **ELI5 —** The learner moves table records into the expected order; a numeric column defines the canonical order.

~~~json
{
  "schema_version": 4,
  "name": "SQL Clause Order",
  "field_content": {
    "Clauses": {
      "shape": "table",
      "profile": "oriented_list"
    }
  },
  "front": [
    {
      "kind": "task",
      "task": "reorder",
      "id": "sql-order",
      "items": { "field": "Clauses" }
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

The oriented_list profile fixes the Number ~ Text columns, unique finite positions, and numeric ordering. Runtime can generate temporary row IDs from their original indexes; a dedicated ID column is not required.

### 10.8 Native Anki Cloze adapter

> **ELI5 —** In native mode, Anki generates Cloze cards from the markers itself.

~~~json
{
  "schema_version": 4,
  "name": "Native Cloze",
  "field_content": {
    "Text": { "shape": "scalar" }
  },
  "front": [
    {
      "kind": "anki_cloze",
      "source": { "field": "Text" }
    }
  ],
  "back": []
}
~~~

The note uses an Anki Cloze note type. The generator is responsible for the correct Anki replacement, not for reimplementing card generation.

### 10.9 Randomized Cloze: one random wording

> **ELI5 —** A List contains several alternate wordings of the same knowledge. Front chooses one, and Back restores that same wording.

~~~json
{
  "schema_version": 4,
  "name": "Randomized Cloze",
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
- **Schema adapter:** reads the target v4 configuration. The conceptual `kind` discriminator intentionally differs from the current v3 `type` key; this is part of the breaking schema migration, not a compatible alias.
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

## 14. Remaining v4 JSON contract decisions

> **ELI5 —** The table profiles are described, but we must ensure the new schema does not lose useful Collection behavior and that Select's input contract is clear.

The remaining decisions before fixing the v4 JSON contract are:

1. **Collection / Matrix:** How do we preserve current generic named columns of types text/boolean/number if the public model is narrowed to Dimensions, Fact, and Oriented List? Do we need a constrained generic Records profile, or should Collection display only named profiles?
2. **Select input:** Keep `contract: "select_options"` as a task-specific interpretation of Boolean ~ Text, or represent options another way. This contract should not become a fourth general-purpose Table profile without a real need.
3. **Dimensions.long:** I recommend keeping it optional because current Activity already accepts two-cell rows and uses short as the fallback.
4. **Select cardinality:** Boolean ~ Text supports one or several correct options; the task cardinality must agree with the number of true rows.

Decisions already reflected in this model:

- Default Role depends on component; the initial set is Focus, Prompt, Recall, Hint, Context.
- A separate Emphasis setting is not introduced.
- Shape defines the normalized logical structure; no separate public Serialization/input-format axis is introduced. The current text parser can later be complemented by a JSON parser with the same output structure.
- Separators belong to the current text parser, are configured per field, and can be overridden through CardConfig.
- The new schema uses three named Table profiles: Dimensions (ID ~ short ~ optional long), Fact (ID1 ~ ID2), and Oriented List (Number ~ Text).
- Distractors is a separate one-column pool of IDs/values; it does not add Fact relations and is not replaced by Boolean flags.
- Select uses a task-specific Boolean ~ Text table: true means correct, false means incorrect. This is not a fourth general-purpose Table profile.
- Number and Boolean remain explicit types where Collection, Sequence, or Select need them; types are not inferred automatically.
- Generic Collection cells remain text-only. The narrow Dimensions.long exception may contain trusted Anki HTML, including a reference to an image in media.
- The user has already tested Randomized Cloze with localStorage in working cards; a separate prototype and client-compatibility check are no longer open blockers.
- No universal required Row ID is introduced.
- Collection remains a useful Matrix/Table View; show_columns is optional and shows every column by default.
- Select remains an Assign profile; Categorize preserves its current many-to-many model; Reorder remains a separate task.
- Regex is sufficient as the Answer validator for current needs.
- Theme is selected by applying CSS in Anki Styling, not by per-note JSON.
- The target for the examples under discussion is `schema_version: 4`; the current implementation remains on Component Mode `schema_version: 3`.
- V4 intentionally changes the component discriminator from `type` to `kind` and field_content from `format + shape` to `shape/profile`; this is a breaking change.
- `name`, `schema_version`, `front`, and `back` belong to the required root envelope.
- `header`, `interaction`, `javascript`, and `local_config` remain optional root capabilities unless their contracts are separately reconsidered.
- V3's `theme: editorial` is not carried into v4 content: users apply CSS in Anki Styling.
- V4 should not introduce `fields`; fields continue to be inferred from component and header references.
- For the next breaking redesign, the POC can use schema v4 after the model is accepted; schema v3 remains unchanged for now.

## 15. Suggested validation and delivery sequence

> **ELI5 —** Agree on the model and verify existing contracts first. Then draw the cards, and only after that change the code.

1. **Validate vocabulary:** agree on Source, Shape, Table profile, Role, Label, Presentation, Task, Evaluation, CardConfig, and Theme. Do not introduce Serialization/input format as a separate public axis.
2. **Validate Shapes and parsers:** Scalar, List, and Table; cover escaping with tests. For List, test separators inside quoted HTML attributes, text nodes, escaped ordinary text, literal backslashes, and HTML tag reopening. For Table, test literal column/row separators, backslashes, delimiters inside HTML-looking text, and profile-specific split limits for Dimensions/Fact/Oriented List.
3. **Validate CardConfig:** test one template-level separator and one per-note override; do the same for Table row/column separators. Confirm empty or invalid CardConfig returns to template defaults.
4. **Validate Table contracts:** Dimensions with ID/short/optional long; Fact with an ID pair; Oriented List with a unique numeric position and text; separately resolve generic Collection Matrix and the Select Boolean/Text contract.
5. **Validate Select and Categorize:** Select with true/false option rows and single/multi cardinality; Categorize with many-to-many Fact and separate Source/Target Distractors. Verify that one ID can be correct for one question and an extra for another.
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
| Schema version | Version of the root JSON contract; Component Mode v3 today, v4 proposed for the breaking redesign |
| Table profile | Semantic Table schema: Dimensions, Fact, or Oriented List |
| Distractors | Extra one-column candidate pool that does not create correct relations |
| Parser | Converts raw text or future JSON input into the normalized Shape |
| Select option key | Boolean ~ Text: true is correct; false is incorrect |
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
