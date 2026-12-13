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

Exactly one question is selected at random and displayed above the answer input each time the card is shown. If `Questions` contains only one item, that item is always shown. With several items, the selected wording can vary between reviews. Every variant is checked against the same `AnswerRegex` field and the same answer input. Question items are plain text; HTML is not interpreted.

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

Install Front, Back and Styling in a Basic note type. The answer input is local to the current card and does not save the typed value. JavaScript is embedded automatically; do not install `javascript.js` separately.
