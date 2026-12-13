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

The Front shows one randomly selected question and a single text input; it deliberately does not show Term, because Term is the correct answer. There is no submit button: the entered text is saved as it is typed. Use Anki's normal Show Answer action to move to Back. Back displays the compact Term and marks it with a colored underline: green for a matching answer, orange for a non-matching or empty answer, and muted gray if the regular expression is invalid. No status text is shown. The same question prompt is repeated on Back.

The current implementation supports one connected Regex Input / Answer Reveal pair per template. When using Answer Reveal, place exactly one Regex Input on Front and exactly one Term component on Back.

If browser storage is unavailable, the selected question falls back to the first prompt and no answer feedback can be preserved between Front and Back. Question items are plain text; HTML is not interpreted.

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
