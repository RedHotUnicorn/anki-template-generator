# SQL clause order example

Create these Anki fields:

- `Question`
- `Clauses`
- `CardConfig` (leave empty to use the template defaults)

Set `Question` to `In which order are these SQL clauses logically processed?`

Put one row per line in `Clauses`. The first column is a numeric position and the second is the clause name.

```text
| 1 ~ FROM
| 2 ~ WHERE
| 3 ~ GROUP BY
| 4 ~ HAVING
| 5 ~ SELECT
| 6 ~ ORDER BY
```

The Front shuffles the clauses. The Back restores the same rows and sorts them by the numeric `position` column. This is a simplified illustration of logical clause processing order; it intentionally omits JOIN/ON, DISTINCT, set operators, and row limits.

For most notes, leave `CardConfig` empty. For an individual note, you can change the selected subset without changing the template:

```json
{
  "components": {
    "sql-clauses": {
      "selection": {
        "mode": "random",
        "count": 4
      }
    }
  }
}
```

The override selects four rows on Front and Back; Back still restores the same four rows and sorts them by `position`. Collection selection options are `all`, `random`, `balanced`, and `all_correct`. The selection override is shared across both sides. Ordering overrides are side-specific:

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

This changes only Front ordering; Back retains its template-defined numeric sort. You can also use `"random"`, `"original"`, or a column sort object such as `{"by":"position","direction":"desc"}`.
