# Local Card Config example

This example demonstrates note-specific delimiter and visual overrides without changing the generated card template.

## Anki fields

Create these four fields:

- `Term`
- `LocalExamples`
- `LocalChoices`
- `CardConfig`

## Field values

### `Term`

```text
die Entscheidung
```

### `LocalExamples`

The template declares the default list separator as ` | `, but this note uses `~~`.

```html
<p>Ziele und Kriterien vor dem Vergleich klären.</p> ~~ <p>Vor- und Nachteile der Möglichkeiten abwägen.</p> ~~ <p>Folgen und mögliche Risiken berücksichtigen.</p>
```

### `LocalChoices`

The template declares the default row separator as a newline followed by `|`, and the default column separator as `~`. This note uses `#` for rows and `::` for columns.

```text
# true :: Ziele und Kriterien vor dem Vergleich klären
# true :: Vor- und Nachteile der Möglichkeiten abwägen
# true :: Folgen und mögliche Risiken berücksichtigen
# false :: Die Auswahl ausschließlich dem Zufall überlassen
# false :: Alle Alternativen vermeiden
```

### `CardConfig`

Paste this JSON into the field. The `fields` block overrides settings by Anki field name; the `components` block overrides behavior by stable component ID. Component selection settings are shared by all sides that use the same component ID, while Collection ordering can be overridden separately for Front and Back.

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
      "row_separator": "\n#",
      "column_separator": "::",
      "show_label": true
    }
  },
  "components": {
    "choices": {
      "selection": {
        "mode": "random",
        "count": 4
      },
      "front": {
        "order": "original"
      },
      "back": {
        "order": "random"
      }
    }
  }
}
```

## Expected behavior

- Front and Back both split `LocalExamples` using `~~`.
- Front and Back both parse `LocalChoices` using the local row and column separators.
- `Term` uses `medium` font size and shows its label on both sides.
- The `LocalExamples` and `LocalChoices` component headings are visible on both sides.
- Front hides the correctness column; Back shows `+` / `−`.
- The Collection with ID `choices` selects four random rows on both sides.
- Front displays the selected rows in their original order; Back displays the same selected subset in random order.
- Clearing `CardConfig` restores the separators, selection, and ordering declared by `template.json`.
- Invalid JSON or unsupported per-field options are ignored; the template defaults remain active and the Diagnostics overlay records a warning when available.
- Supported visual overrides are `show_label` for label-capable components and `font_size` for `term` (`small`, `medium`, `large`, or `xlarge`).

A Collection or Activity can also be overridden by component ID. For example, this is a valid standalone value for the SQL Clause Order card's `CardConfig` field; it changes only the Front order and leaves the Back's numeric sort untouched:

```json
{
  "components": {
    "sql-clauses": {
      "front": {
        "order": "original"
      }
    }
  }
}
```

For Categorize Activity, the same structure can override its selection:

```json
{
  "components": {
    "city_categories": {
      "selection": {
        "mode": "random",
        "count": 2
      }
    }
  }
}
```

The `CardConfig` field is plain JSON text. Keep it as text rather than HTML. To represent HTML-sensitive characters in a JSON string, use JSON Unicode escapes (for example `\\u0026` for `&`) so HTML textarea parsing does not alter the value.
