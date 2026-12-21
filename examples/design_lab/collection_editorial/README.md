# Editorial interactive-item visual concept

This concept revises the initial Collection-only mockup. It treats Collection, Categorize / choice selection, and Sequence as related members of one **interactive-item family**, while preserving their different information structures and task behavior.

## Files

- `collection-editorial-wide.svg` — desktop composition showing three related task patterns.
- `collection-editorial-narrow.svg` — narrow phone composition with the same feedback states.

## Revised visual direction

The previous draft used white inner panels on a warm canvas. That created a generic nested-card appearance and weakened the approved Concept A / Lexicographic editorial language. This revision uses one continuous warm paper ground (`#f3f0e8`) across the card. It removes white inset panels and individual row cards. Content is structured with typography, open rows, fixed alignment gutters, and fine horizontal rules.

### Shared visual grammar

Across task families, an item may have these semantic states:

- **Neutral:** available / not selected / no result emphasis.
- **Selected or focused:** the learner's current interaction target; focus remains distinct from correctness.
- **Correct:** the submitted choice or position is correct.
- **Incorrect:** the learner selected an incorrect choice or submitted an item in the wrong position.
- **Missed correct:** a correct answer was not selected.

The Back result uses a marker plus a short visible text status. Color supports the meaning but never carries it alone. For a multi-answer question, distinguish at least:
- selected correct answer — `Your choice · correct`;
- selected incorrect answer — `Your choice · incorrect`;
- correct answer not selected — `Correct · not selected`;
- unselected distractor — neutral.

Sequence uses the same correctness vocabulary, but keeps its ordinal gutter and compares the submitted item with the expected item. It must not be forced into the choice-list layout.

## Relationship without forced unification

- **Collection** presents typed, user-authored structured rows. In the Structured Choices example, the Back boolean marker describes the row's stored value; it does not mean Collection currently tracks a learner selection.
- **Categorize** is an implemented multi-match selection task: a question can have multiple correct categories, a category can be reused, and results distinguish matched, incorrect, and missing choices.
- **Sequence** is an implemented ordering task: its result compares the submitted item at each position with the canonical item.
- **Multiple Choice** is a useful related design pattern for a future or separately implemented choice task. This repository does not currently contain a component named `multichoice`; these mockups do not add one.

The shared layer is the visual language for items, focus, selection, and result states—not a universal component, schema, runtime, or forced common layout.

## Scope and limits

These SVGs are static design artifacts. They do not simulate Anki rendering, answer persistence, selection logic, sorting, or touch interaction. They do not change production CSS, component markup, schema, or JavaScript.

After the direction is accepted, keep the first implementation presentation-only and apply styles to the existing semantic hooks. Test each affected component in Anki separately, including correct, incorrect, and partially correct attempts.
