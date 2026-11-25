# Anki Template Generator

A small Python CLI that validates structured note data and generates responsive HTML/CSS templates and Anki-importable TSV for configured note types.

## Note types

- `basic` — one card with front and back fields.
- `basic_reversed` — creates forward and reversed card templates.
- `cloze` — requires exactly one `cloze` field containing valid Anki deletion markers, such as `{{c1::answer}}`; hints use `{{c1::answer::hint}}`. Reusing a number groups deletions.

## HTML templates

Generated templates include:

- Responsive sizing for desktop and mobile cards
- Anki dark mode support through `.nightMode`
- Maximum image size and `overflow-wrap` for long text
- Empty field sections via Anki field guards
- Separate front/back field placement
- Reversed card templates for `basic_reversed`
- Cloze markup on both faces without duplicated extra fields

```bash
python3 generator.py generate config.example.json --output generated/vocabulary
python3 -m unittest -v
```

## Batch validation

Validation accepts one JSON object, a JSON array, or JSON Lines (`.jsonl`). Batch validation can print every record and continue after errors.

```bash
python3 generator.py validate config.example.json cards.json --report
python3 generator.py validate config.example.json cards.jsonl --report
python3 generator.py validate config.example.json cards.json --media-dir ./media --report
```

## TSV export

```bash
python3 generator.py export-tsv config.example.json cards.json notes.tsv
python3 generator.py export-tsv config.example.json cards.jsonl notes.tsv --media-dir ./media
```

The exporter refuses to write output if a record is invalid.
