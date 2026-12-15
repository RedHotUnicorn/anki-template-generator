# Structured Choices example

Create these Anki fields:

- `Question`
- `Choices`

Put one row per line in `Choices`. Each row begins with `|`; `~` separates columns.

```text
| true ~ aufstehen
| false ~ verstehen
| true ~ einkaufen
| false ~ bekommen
| true ~ anrufen
| false ~ behalten
| false ~ besuchen
| true ~ mitkommen
| false ~ bewerben
| true ~ zurückkommen
| false ~ behalten
```

The Front shows five selected values without revealing correctness. The Back restores the same five values and marks each one with `+` or `−`.

The `balanced` selection aims for an even split between true and false values. When one group does not contain enough rows, remaining slots are filled from the other group.
