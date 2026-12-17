# Local Card Config example

This example demonstrates note-specific delimiter overrides without changing the generated card template.

## Anki fields

Create these four fields:

- `Term`
- `Examples`
- `Choices`
- `CardConfig`

## Field values

### `Term`

```text
die Entscheidung
```

### `Examples`

The template declares the default list separator as ` | `, but this note uses `~~`.

```html
<p>Ziele und Kriterien vor dem Vergleich klären.</p> ~~ <p>Vor- und Nachteile der Möglichkeiten abwägen.</p> ~~ <p>Folgen und mögliche Risiken berücksichtigen.</p>
```

### `Choices`

The template declares the default row separator as a newline followed by `|`, and the default column separator as `~`. This note uses `#` for rows and `::` for columns.

```text
# true :: Ziele und Kriterien vor dem Vergleich klären
# true :: Vor- und Nachteile der Möglichkeiten abwägen
# true :: Folgen und mögliche Risiken berücksichtigen
# false :: Die Auswahl ausschließlich dem Zufall überlassen
# false :: Alle Alternativen vermeiden
```

### `CardConfig`

Paste this JSON into the field. The values in this field override only the matching separators for this note.

```json
{
  "fields": {
    "Examples": {
      "separator": "~~"
    },
    "Choices": {
      "row_separator": "\\n#",
      "column_separator": "::"
    }
  }
}
```

## Expected behavior

- Front and Back both split `Examples` using `~~`.
- Front and Back both parse `Choices` using the local row and column separators.
- Front hides the correctness column; Back shows `+` / `−`.
- Clearing `CardConfig` restores the separators declared by `template.json`.
- Invalid JSON or unsupported per-field options are ignored; the template defaults remain active and the Diagnostics overlay records a warning when available.

The `CardConfig` field is plain JSON text. Keep it as text rather than HTML. To represent HTML-sensitive characters in a JSON string, use JSON Unicode escapes (for example `\\u0026` for `&`) so HTML textarea parsing does not alter the value.
