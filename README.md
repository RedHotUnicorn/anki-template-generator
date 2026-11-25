# Anki Template Generator

A small Python CLI that validates structured note data and generates ready-to-paste HTML/CSS templates for Anki. Configuration is versioned and explicitly selects a note type; fields remain simple and reusable.

## Note types

- `basic` — front and back fields create one card.
- `basic_reversed` — also generates a second, reversed card template.
- `cloze` — requires one `cloze` field containing Anki deletions such as `{{c1::answer}}`.

Supported field types are `text`, `image`, `audio`, and `cloze`. Text is stored as a single string; use separate fields for examples, hints, context, or translations. Image/audio values are filenames (not paths or embedded data). `lang` is an optional language tag applied to text containers. `side` can be `front`, `back`, or `both`; it defaults to `back` (and `both` for the cloze field). Unknown note types and field types are rejected.

## Configuration and card data

See `config.example.json` and `examples/card.example.json` for a vocabulary note. Cloze examples are in `examples/cloze.config.json` and `examples/cloze.card.json`.

Every config must include `schema_version: 1`, a `note_type`, and a non-empty ordered `fields` array. Field names must start with a letter and contain only letters, digits, or underscores. Use `required: true` for mandatory values. Cloze configs require exactly one `cloze` field; basic configs require visible fields on both sides. Legacy configs are intentionally rejected.

## Run

```bash
python3 generator.py generate config.example.json --output generated/vocabulary
python3 generator.py validate config.example.json examples/card.example.json
python3 generator.py generate examples/cloze.config.json --output generated/cloze
python3 generator.py validate examples/cloze.config.json examples/cloze.card.json
python3 -m unittest -v
```

To check media references against a directory:

```bash
python3 generator.py validate config.example.json examples/card.example.json --media-dir ./media
```

Validation always checks that media values are simple filenames; `--media-dir` additionally checks that each referenced file exists. The generator does not copy or package media: add referenced files to Anki's collection media folder before importing notes.

## Install generated templates in Anki

Create a note type and its fields in the order listed by generated `FIELDS.md`. Copy `front.html` and `back.html` into the card template editor and `style.css` into styling. For `basic_reversed`, create a second card template using `reverse_front.html` and `reverse_back.html`. For `cloze`, choose Anki's Cloze note type and use its generated front/back templates. Import note data separately; this tool does not generate an Anki package or import records.

## Validation and tests

The validator checks config shape, field values, required values, safe media filenames, and cloze markers. Run the standard-library unit suite with `python3 -m unittest -v`.
