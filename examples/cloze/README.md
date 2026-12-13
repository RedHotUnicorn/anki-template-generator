# Cloze component example

Create an Anki note type using the **Cloze** note type and add a field named `Text`.

Example field value:

```text
Der {{c1::Hund}} schläft.
```

Generate the templates:

```bash
python generator.py generate examples/cloze/template.json --output generated
```

Install the generated Front Template, Back Template and Styling. The component uses Anki's native `{{cloze:Text}}` filter; it does not implement cloze deletion itself. A Basic note type is not sufficient.
