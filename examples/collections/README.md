# Structured collection examples

These examples demonstrate the generic `collection` component, which reads a multi-column table directly from one Anki field.

- [Structured Choices](choices/README.md): balanced selection of correct/incorrect choices, hidden correctness on Front, and visible `+` / `−` markers on Back.
- [SQL Clause Order](sql-order/README.md): shuffle SQL clauses on Front and sort the same rows numerically on Back.

Both examples use a human-editable row format:

```text
| true ~ aufstehen
| false ~ verstehen
```

The row and column separators are configurable in `field_content`. The JSON schema defines the column names and types; the values remain editable as plain text in Anki.
