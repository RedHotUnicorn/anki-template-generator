# Regex Input example

This Component Mode example demonstrates a minimal answer flow with several equivalent question prompts and one regular-expression checker.

## Anki fields

Create these fields:

- `AnswerRegex`: a JavaScript regular expression that accepts the answer.
- `Questions`: optional question prompts separated by `|`.
- `Term`: the correct answer (for example, `Hund`).

Example values:

```text
AnswerRegex: /(der\s*)?Hund/i
Questions: What is the German word for dog? | Translate “dog” into German. | How do you say “dog” in German?
Term: Hund
```

The Front shows one randomly selected question and a single text input; it deliberately does not show Term, because Term is the correct answer. There is no submit button: the entered text is saved as it is typed. The prompt and answer live in an open Editorial section bounded by quiet horizontal rules, with small `Question` / `Your answer` captions, serif reading typography, and an underlined input with a visible focus state. There is no nested white panel or app-style button. Use Anki's normal Show Answer action to move to Back. Back repeats the selected question first with the same reading treatment, then displays the compact Term as the correct answer. Term receives a solid green underline for a matching answer, a dashed orange underline for a non-matching or empty answer, and a dotted muted-gray underline if the regular expression is invalid. No visible status text is shown. Keep `answer_reveal` before `term` in the Back component array to preserve the question → answer reading order.

The current implementation supports one connected Regex Input / Answer Reveal pair per template. When using Answer Reveal, place exactly one Regex Input on Front and exactly one Term component on Back.

If browser storage is unavailable, the selected question falls back to the first prompt and no answer feedback can be preserved between Front and Back. Question items are always rendered as Anki HTML. Ordinary text works without markup; formatting and HTML media can be placed in the same field. No `item_mode` setting is required. The selected question is rendered the same way on Front and Back. Treat HTML in these fields as trusted content; add images through Anki's editor so their media references are managed by Anki.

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
