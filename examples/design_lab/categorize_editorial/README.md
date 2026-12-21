# Editorial Categorize — three-view concept

This is the authoritative Categorize mockup for the Editorial theme. It supersedes the Categorize portions of the earlier combined `collection_editorial` SVGs; those files remain useful only as Collection / Sequence context.

## The interaction has three distinct views

### 1. Front — edit the current question

The learner sees one current question, its selected answers, and the full flat category pool.

- The pool is a set of answer choices, not content tabs or nested categories.
- More than one category may be selected for the current question.
- A category may be reused by several questions.
- Category focus and selection are independent: Previous / Next group actions move focus; the answer-toggle action adds or removes the focused relation.
- Question navigation is separate from category navigation.
- On a wide card the current flex layout can show the pool in two columns; on a narrow phone it becomes one full-width column. Keep touch targets at least 44px high.

### 2. Front — Overview

Overview is a separate, read-only view, not another question and not the Back result view.

- It lists every question in the exercise.
- Each row shows all current selections for that question, or `No answers selected`.
- The current question has a quiet current marker.
- Tapping a question row returns to editing that question; `Back to editing` returns to the previously active question.
- Opening Overview does not change or discard assignments.

This reflects the current `activity_ui.js` controller and renderer.

### 3. Back — results for every question

The Back shows the exercise summary and all per-question results together.

The mockup makes the learner's selection and the expected relation understandable in one list:

- **Selected · correct** — the learner selected a valid relation.
- **Missed · correct** — the relation belongs to the question but was not selected.
- **Selected · extra** — the learner selected a relation that does not belong to this question.

The category pool is shown once at the top. Each question then shows every expected relation and every extra selection relevant to that question. Neutral distractors are not repeated under every result. A repeated category can therefore have a different status for different questions: Bavaria is an extra selection for Berlin but a correct relation for Munich.

This combined Back list is a presentation proposal based on the existing attempt and evaluator data (`groups`, `selectedGroupIds`, `matchedGroupIds`, `missingGroupIds`, and `incorrectGroupIds`). It requires a later presentation-only renderer update; it does not require a new schema or a change to answer evaluation.

## Sample state shown

The three mockups use the same consistent example attempt:

| Question | Learner selections | Expected relations |
| --- | --- | --- |
| Berlin | Germany, Bavaria | Germany, Europe |
| Munich | Germany, Bavaria, Europe | Germany, Bavaria, Europe |
| Paris | None | France, Europe |

This produces one correct, one partially correct, and one unanswered question. It also shows why the same category must be evaluated in the context of each question.

## Visual treatment

Use the existing Editorial foundation rather than inventing a separate theme: warm `#f6f4ef` canvas, white component surfaces, subtle borders, rounded touch controls, Inter/system sans typography, existing green focus/selection language, and explicit text labels for result states. Avoid using colour as the only signal.

The SVGs are static layout studies. They do not simulate Anki rendering, answer persistence, focus movement, or touch behavior. No production CSS, markup, schema, or JavaScript is changed by this concept.
