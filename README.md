# Anki Template Generator

MVP JSON-configured generator for simple Anki card templates.

## Generate

```bash
python3 generator.py config.example.json --output generated/example
```

The output contains `front.html`, `back.html`, `style.css`, and `FIELDS.md`.

## ExamplesJSON format

Use one JSON array in the `ExamplesJSON` field:

```json
[
  {
    "de": "Ich trinke gern Kaffee.",
    "native": "Я люблю пить кофе.",
    "audio": "kaffee.mp3"
  },
  {
    "de": "Der Kaffee ist heiß.",
    "native": "Кофе горячий.",
    "audio": null
  }
]
```

- `de` is required.
- `native` is optional.
- `audio` is optional and stores an Anki media filename, for example `kaffee.mp3`, not `[sound:...]`.
- Set `random_example` to `true` to choose and remember one example per card-side session.
- Set it to `false` to always select the first example.

Term audio remains in a separate Anki field and is rendered through the existing hidden source plus 🔊 button. `window.userJs1()` plays the term audio.

The random example is displayed only on the back. The layout keeps term, definition, context, and example slots in fixed positions.
