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
