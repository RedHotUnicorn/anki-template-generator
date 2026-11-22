# Anki Template Generator

## Fixed field types

- `plain_text` — one plain-text string.
- `plain_text_list` — a non-empty JSON array of plain-text strings.
- `term` — object with required `text` and optional `audio`.
- `examples` — array of objects with required `text`, optional `translation`, optional `audio`.

HTML is not interpreted. Term and definition are mandatory.

## CLI

```bash
python3 generator.py generate config.example.json --output generated/example
python3 generator.py validate config.example.json examples/card.example.json
python3 -m unittest -v
```

## Card field values

See `examples/card.example.json` for a complete valid example.

### TermJSON

```json
{"text":"aufgeben","audio":"aufgeben.mp3"}
```

### DefinitionsJSON

```json
["Перестать пытаться.","Отказаться от обязательства."]
```

## Validation rules

- `term` and `definition` fields are always required.
- Plain-text values must be non-empty strings.
- `plain_text_list` must be a non-empty array of non-empty strings.
- A term object requires `text`; `audio` may be a filename or `null`.
- Each example requires `text`; `translation` and `audio` may be omitted or `null`.
