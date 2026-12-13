# Regex Input component example

Create these Anki fields:

- `Term`
- `Questions`
- `AnswerRegex`
- `Answer`

`Questions` contains one or more alternative formulations that all expect the same answer. Separate questions with the configured `|` delimiter:

```text
What is the German word for dog? | Translate “dog” into German. | How do you say “dog” in German?
```

Exactly one question is selected at random on Front and displayed above the answer input. If `Questions` contains only one item, it is always shown. All variants share the same `AnswerRegex` field and input. The selected question index is saved in guarded `localStorage` so `answer_reveal` can repeat the same wording on Back. If storage is unavailable, the Front uses the first question as a safe fallback. Question items are plain text; HTML is not interpreted.

`AnswerRegex` contains a JavaScript regular expression. Both raw patterns and slash-delimited patterns with flags are accepted:

```text
(der\\s*)?Hund
/(der\\s*)?Hund/i
```

The first example is case-sensitive; the second uses the `i` flag. Supported inline flags are `i`, `m`, `s`, and `u`. Global/sticky flags are intentionally unsupported because they make repeated checks stateful.

The whole answer must match: a matching substring with extra characters is incorrect. Press Enter or click **Проверить**. Invalid patterns and unsupported flags are reported in the component instead of breaking the card.

Generate the templates:

```bash
python generator.py generate examples/regex_input/template.json --output generated
```

Install Front, Back and Styling in a Basic note type. Back shows the exact question selected on Front and the correct `Answer`; the Term is shown in compact form. The typed answer is local to the current card and is not saved. JavaScript is embedded automatically; do not install `javascript.js` separately. The example uses `id: "main_qa"` on Regex Input and `for: "main_qa"` on Answer Reveal to link the two sides.
