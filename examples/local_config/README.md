# Local Card Config example

This example demonstrates note-specific delimiter and visual overrides without changing the generated card template.

## Anki fields

Create these four fields:

- `Term`
- `LocalLocalExamples`
- `LocalLocalChoices`
- `CardConfig`

## Field values

### `Term`

```text
die Entscheidung
```

### `LocalLocalExamples`

The template declares the default list separator as ` | `, but this note uses `~~`.

```html
<p>Ziele und Kriterien vor dem Vergleich klären.</p> ~~ <p>Vor- und Nachteile der Möglichkeiten abwägen.</p> ~~ <p>Folgen und mögliche Risiken berücksichtigen.</p>
```

### `LocalLocalChoices`

The template declares the default row separator as a newline followed by `|`, and the default column separator as `~`. This note uses `#` for rows and `::` for columns.

```text
# true :: Ziele und Kriterien vor dem Vergleich klären
# true :: Vor- und Nachteile der Möglichkeiten abwägen
# true :: Folgen und mögliche Risiken berücksichtigen
# false :: Die Auswahl ausschließlich dem Zufall überlassen
# false :: Alle Alternativen vermeiden
```

### `CardConfig`

Paste this JSON into the field. The values override matching separators and visual settings for this note. Labels are normally hidden; the example turns them on for selected components and makes the Term smaller.

```json
{
  "fields": {
    "Term": {
      "font_size": "medium",
      "show_label": true
    },
    "LocalExamples": {
      "separator": "~~",
      "show_label": true
    },
    "LocalChoices": {
      "row_separator": "\\n#",
      "column_separator": "::",
      "show_label": true
    }
  }
}
```

## Expected behavior

- Front and Back both split `LocalLocalExamples` using `~~`.
- Front and Back both parse `LocalLocalChoices` using the local row and column separators.
- `Term` uses `medium` font size and shows its label on both sides.
- The `LocalLocalExamples` and `LocalLocalChoices` component headings are visible on both sides.
- Front hides the correctness column; Back shows `+` / `−`.
- Clearing `CardConfig` restores the separators declared by `template.json`.
- Invalid JSON or unsupported per-field options are ignored; the template defaults remain active and the Diagnostics overlay records a warning when available.
- Supported visual overrides are `show_label` for label-capable components and `font_size` for `term` (`small`, `medium`, `large`, or `xlarge`).

The `CardConfig` field is plain JSON text. Keep it as text rather than HTML. To represent HTML-sensitive characters in a JSON string, use JSON Unicode escapes (for example `\\u0026` for `&`) so HTML textarea parsing does not alter the value.
