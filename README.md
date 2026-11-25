# Anki Template Generator

A small Python CLI that validates structured note data and generates HTML/CSS templates for Anki. Configuration is versioned and explicitly selects a note type.

## Note types

- `basic` — one card with front and back fields.
- `basic_reversed` — adds a reversed card template.
- `cloze` — requires exactly one `cloze` field and valid `{{c1::answer}}` markers. Optional hints use `{{c1::answer::hint}}`.

Supported field types are `text`, `image`, `audio`, and `cloze`. Field sides are `front`, `back`, or `both`. Cloze fields are rendered on both sides. Extra fields are not duplicated across sides.

## Run

```bash
python3 generator.py generate config.example.json --output generated/vocabulary
python3 generator.py validate config.example.json examples/card.example.json
python3 generator.py generate examples/cloze.config.json --output generated/cloze
python3 generator.py validate examples/cloze.config.json examples/cloze.card.json
python3 -m unittest -v
```

The validator accepts a single card object, a JSON array of cards, or JSON Lines (`.jsonl`) with one card per line.

```bash
python3 generator.py validate config.example.json cards.json
python3 generator.py validate config.example.json cards.jsonl
python3 generator.py validate config.example.json cards.json --media-dir ./media
```

Array and JSONL validation reports the record label and field error for invalid entries. Unknown fields are rejected. Legacy configs are intentionally unsupported.

Media values must be simple filenames. `--media-dir` additionally checks that files exist; the generator does not copy media into Anki's collection.

## Install generated templates

Create fields in the order listed by generated `FIELDS.md`, paste the generated templates into Anki, and add referenced media to Anki's collection media folder.
