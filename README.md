# Anki Template Generator

MVP JSON-configured generator for simple Anki card templates.

## Generate

```bash
python3 generator.py config.example.json --output generated/example
```

The generated directory contains:

- `front.html`
- `back.html`
- `style.css`
- `FIELDS.md`

## JSON config

```json
{
  "fields": {
    "term": "Term",
    "term_audio": "TermAudio",
    "definition": "Definition",
    "context": "Context",
    "examples": "Examples",
    "example_audio": "ExampleAudio"
  }
}
```

`examples` and `context` may contain multiple pipe-separated values. The MVP keeps the layout fixed: term first, definition second, context third, and examples fourth. Audio is hidden behind a 🔊 button. `window.userJs1()` plays the term audio when available.
