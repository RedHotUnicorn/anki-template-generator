# Regex Input example

This Component Mode example demonstrates a minimal answer flow with several equivalent question prompts and one regular-expression checker.

## Anki fields

Create these fields:

- `Term`: the correct answer (for example, `Hund`).
- `AnswerRegex`: a JavaScript regular expression that accepts the answer.
- `Questions`: optional question prompts separated by `|`.

Example values:

```text
Term: Hund
AnswerRegex: /(der\s*)?Hund/i
Questions: What is the German word for dog? | Translate “dog” into German. | How do you say “dog” in German?
```

The Front shows one randomly selected question and a single text input. There is no submit button: the entered text is saved as it is typed. Use Anki's normal Show Answer action to move to Back. Back displays the compact Term (the correct answer) and a small color-only callout: green for a matching answer and orange for a non-matching or empty answer. No status text is shown. A malformed regex uses a muted gray indicator instead. The same question prompt is repeated on Back.

If browser storage is unavailable, the selected question falls back to the first prompt and no answer feedback can be preserved between Front and Back. By default, question items are rendered as plain text. To preserve Anki HTML formatting and media, set `field_content.Questions.item_mode` to `html`:

```json
"field_content": {
  "Questions": {
    "format": "delimited",
    "shape": "list",
    "separator": "|",
    "item_mode": "html"
  }
}
```

The same mode is used on Back, so the selected question is displayed consistently on both sides. HTML mode treats the field as trusted Anki content; add images through Anki's editor so their media references are managed by Anki.

`AnswerRegex` accepts raw patterns and slash-delimited patterns with flags:

```text
(der\s*)?Hund
/(der\s*)?Hund/i
```

Supported flags are `i`, `m`, `s`, and `u`. Matching must cover the entire entered value.

## Generate

From the repository root:

```bash
python generator.py generate examples/regex_input/template.json --output generated
```

Install Front, Back, and Styling in an Anki Basic note type. JavaScript is embedded automatically; do not install `javascript.js` separately. The example uses `id: "main_qa"` on Regex Input and `for: "main_qa"` on Answer Reveal to link both sides.
