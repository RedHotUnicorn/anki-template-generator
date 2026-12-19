# Hint component example

The Hint component reveals a series of text hints one at a time.

## Anki fields

Create these fields:

- `Term`
- `Hints`

Example `Hints` value:

```text
d__ H___|d__ Hund
```

The separator is defined in `field_content`. The field contains only actual hints; the placeholder is configured on the component. Progressive Hint levels preserve their source order by default. Add `"order": "random"` to the component only when shuffled hints are intended.

## Behavior

- `stop`: starts at the placeholder and stops on the final hint.
- `cycle`: starts at the placeholder, then cycles through actual hints without showing the placeholder again.

The level counter starts at `0 / N`, then shows the revealed hint level.

## Generate

```bash
python generator.py generate examples/hint/template.json --output generated
```

Import the generated Front Template, Back Template and Styling into an Anki note type. The note type can be Basic.
