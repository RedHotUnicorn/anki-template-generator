# Regex Input component example

Create these Anki fields:

- `Term`
- `AnswerRegex`
- `Answer`

`AnswerRegex` contains a JavaScript regular expression. Both raw patterns and slash-delimited patterns with flags are accepted:

```text
(der\s*)?Hund
/(der\s*)?Hund/i
```

The first example is case-sensitive; the second uses the `i` flag. Supported inline flags are `i`, `m`, `s`, and `u`. Global/sticky flags are intentionally unsupported because they make repeated checks stateful.

The whole answer must match: a matching substring with extra characters is incorrect. Press Enter or click **Проверить**. Invalid patterns and unsupported flags are reported in the component instead of breaking the card.

Generate the templates:

```bash
python generator.py generate examples/regex_input/template.json --output generated
```

Install Front, Back and Styling in a Basic note type. The answer input is local to the current card and does not save the typed value. JavaScript is embedded automatically; do not install `javascript.js` separately.
