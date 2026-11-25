# Anki Template Generator

A small Python CLI that validates structured note data and generates HTML/CSS templates and Anki-importable TSV for configured note types.

## Note types

- `basic` — one card with front and back fields.
- `basic_reversed` — creates forward and reversed card templates.
- `cloze` — requires exactly one `cloze` field containing valid Anki deletion markers, such as `{{c1::answer}}`; hints use `{{c1::answer::hint}}`. Reusing a number groups deletions, matching Anki behavior.

Supported field types are `text`, `image`, `audio`, and `cloze`. Field sides are `front`, `back`, or `both`. Cloze fields render on both card faces. Other fields follow their configured side, and `both` fields do not duplicate on the answer side.

## Run

```bash
python3 generator.py generate config.example.json --output generated/vocabulary
python3 generator.py validate config.example.json examples/card.example.json
python3 generator.py generate examples/cloze.config.json --output generated/cloze
python3 generator.py validate examples/cloze.config.json examples/cloze.card.json
python3 -m unittest -v
```

Validation accepts one JSON object, a JSON array, or JSON Lines (`.jsonl`). Batch validation stops only after checking every record; add `--report` to print per-record status and a valid/total summary. Invalid records make the command exit nonzero.

```bash
python3 generator.py validate config.example.json examples/cards.json --report
python3 generator.py validate config.example.json examples/cloze.cards.jsonl --report
python3 generator.py validate config.example.json examples/cards.json --media-dir ./media --report
```

## Export notes for Anki

Export validated records as TSV in the configured field order. The file includes Anki import directives and can be imported as notes; templates and media are still installed separately.

```bash
python3 generator.py export-tsv config.example.json examples/cards.json notes.tsv
python3 generator.py export-tsv config.example.json examples/cards.jsonl notes.tsv --media-dir ./media
```

The exporter refuses to write output if any record is invalid. Media values must be simple filenames; `--media-dir` also checks that files exist. The generator does not copy media into Anki's collection.

## Install generated templates

Create fields in the order listed by generated `FIELDS.md`, paste templates into Anki, and add referenced media to Anki's collection media folder. For `basic_reversed`, configure a second card template using `reverse_front.html` and `reverse_back.html`. For `cloze`, use Anki's Cloze note type.
