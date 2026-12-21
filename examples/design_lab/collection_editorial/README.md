# Editorial Collection and Categorize visual concept

This revision clarifies the difference between a structured Collection and an interactive Categorize Activity.

## The essential distinction

**Collection is a list of typed records.** Its rows display field values (text, boolean, number). The `true/false` markers in the Structured Choices example describe stored row data; they are not the learner's current answer and do not indicate category navigation.

**Categorize is a question-to-category assignment task.** The learner sees one current question (for example, Berlin) and can assign one or more categories from the available category set. A category may be reused across multiple questions. The categories are a flat set in the current data model; this concept does not invent nested categories or category groups.

## Front: make category navigation visible

Keep the entire category set in a vertical, scrollable list. Give the currently focused category a clear but restrained focus marker (the existing runtime distinguishes `is-focused` from `is-selected`). Selected categories keep their independent checkmark. This makes it obvious that the learner can move focus through the available categories and toggle each relation separately.

Do not turn these categories into content tabs: they are selectable answer options for the current question, not separate content pages. On phones, a vertical list is preferable to a row of tiny horizontal tabs when there may be many or long category names. Keep the existing touch-friendly row targets.

## Back: show the complete category set at once

For each question/result panel, show every available category in one list. Do not split the learner's selections and the correct answer set into two separate chip groups. Use one status per category:
- **Selected · correct** — the learner assigned a valid link.
- **Missed · correct** — the category belongs here, but the learner did not select it.
- **Selected · wrong** — the learner assigned an invalid link.
- **Not selected** — neutral distractor.

This preserves the result view the owner liked: all categories are visible at once, including incorrect choices. Repeated categories such as Europe can appear in the result for multiple cities, reflecting the many-to-many relation.

## Sequence

Sequence keeps its own ordered list and ordinal gutter. It shares the visual state language (correct / incorrect) but is not made to look like a category selector.

## Visual treatment

Use one continuous warm paper ground (`#f3f0e8`), open rows, fixed alignment gutters, editorial typography, and thin dividers. Avoid white inset panels and nested row cards.

## References

- [LINE Design System — expanded category tab list](https://designsystem.line.me/LDSG/components/navigations/tab-expanded-tab-list-en/) — demonstrates how a large category set can remain visible and navigable on mobile.
- [Visa Product Design System — filters](https://design.visa.com/patterns/filters/) — distinguishes multi-select listboxes and chips, and recommends choosing a layout to fit the task and available space.
- [Microsoft CoreAI Design System — TabList](https://microsoft.github.io/coreai-design-system/components/TabList/) — defines tabs as navigation between related content categories. This distinction is why the current Categorize options should not be styled as tabs: they are answer choices, not separate content panels.

## Scope

These SVGs are static design artifacts. They do not simulate Anki rendering, answer persistence, selection logic, or touch behavior. They do not change production CSS, component markup, schema, or JavaScript. The only existing behavior represented is question/category focus navigation, independent category selection, and the many-to-many result states already implemented in Categorize.
