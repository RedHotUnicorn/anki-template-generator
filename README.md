# Anki Template Generator

MVP JSON-configured generator for simple Anki card templates.

## Fixed field types

- `plain_text` — a single plain-text JSON string.
- `plain_text_list` — a JSON array of plain-text strings.
- `term` — an object with required `text` and optional `audio`.
- `examples` — a JSON array of objects with required `text`, optional `translation`, and optional `audio`.

HTML is not interpreted. This MVP uses plain text only.

## Generate

```bash
python3 generator.py config.example.json --output generated/example
python3 -m unittest -v
```

The output contains `front.html`, `back.html`, `style.css`, and `FIELDS.md`.

## Card field values

### TermJSON

```json
{
  "text": "aufgeben",
  "audio": "aufgeben.mp3"
}
```

### DefinitionsJSON

```json
[
  "Перестать пытаться.",
  "Отказаться от обязательства."
]
```

### ContextJSON

```json
[
  "О работе или учёбе",
  "Без объективно безвыходной ситуации"
]
```

### ExamplesJSON

```json
[
  {
    "text": "Er gibt nicht auf.",
    "translation": "Он не сдаётся.",
    "audio": "example-1.mp3"
  },
  {
    "text": "Sie hat ihren Job aufgegeben.",
    "translation": "Она оставила свою работу.",
    "audio": null
  }
]
```

Set `random_example` to `true` to select and remember one example per card. Set it to `false` to always select the first example.
