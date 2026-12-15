# HTML audio list example

This example demonstrates a single Anki field containing multiple HTML items, each with its own audio player.

Generate the template bundle from the repository root:

```bash
python3 generator.py generate examples/audio_list/template.json --output /tmp/anki-template-generator-audio-list
```

Create a Basic note type with these fields, in order:

1. `Term`
2. `Examples`

Install the generated `front.html`, `back.html`, and `styling.css` in the note type's card template editor.

Use this as the value of the `Examples` field (replace the MP3 names with files added to the note through Anki):

```html
<p><em>Ich habe eine Entscheidung getroffen.</em> — I made a decision.</p><audio controls preload="none" src="example-01.mp3"></audio> |
<p><em>Ich kann mich nicht entscheiden.</em> — I cannot make up my mind.</p><audio controls preload="none" src="example-02.mp3"></audio>
```

The `|` separates the two list items. `item_mode: "html"` keeps the markup inside each item, so the text and its audio player are shown together. The repeatable-list runtime preserves shared HTML wrappers around list content; no extra per-component switch is required.

Add `example-01.mp3` and `example-02.mp3` through Anki's media editor or by inserting the audio into the field, and make sure the `src` filenames match the media filenames exactly. The example contains no audio files.

With `display.mode: "step"`, only one example is visible at a time. AnkiMobile User Action 1 is mapped to `audio.replay`, which targets visible audio elements rather than hidden examples.
