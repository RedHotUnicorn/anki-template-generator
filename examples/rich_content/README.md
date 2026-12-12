# Rich Content example

Generate the template bundle from the repository root:

```bash
python3 generator.py generate examples/rich_content/template.json --output /tmp/anki-template-generator-rich-content
```

Create an Anki note type with these fields, in order:

1. `Term`
2. `Explanation`

Install the generated `front.html`, `back.html`, and `styling.css` in the note type's card template editor. The Front shows `Term`; the Back shows the complete `Explanation` field when it is non-empty.

For a mixed-content test, insert the image and audio using Anki's editor, then add surrounding text such as:

```html
<p>Look at this illustration.</p>
<img src="diagram.jpg">
<p>Listen to the pronunciation:</p>
[sound:pronunciation.mp3]
<p>Additional explanation.</p>
```

Add the image and audio using Anki's editor so Anki manages the media files. Replace `diagram.jpg` and `pronunciation.mp3` with the filenames inserted by Anki. The generator only wraps and styles the field; Anki processes the field content and its media references.
