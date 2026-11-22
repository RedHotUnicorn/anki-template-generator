#!/usr/bin/env python3

import argparse
import html
import json
from pathlib import Path


def must_mapping(value, name):
    if not isinstance(value, dict):
        raise ValueError(f"'{name}' must be a JSON object")


def must_string(value, name):
    if not isinstance(value, str) or not value:
        raise ValueError(f"'{name}' must be a non-empty string")


def anki_field(field_name):
    must_string(field_name, "field name")
    return "{{{{{0}}}}}".format(field_name)


def conditional(field_name, body):
    must_string(field_name, "field name")
    return "{{{{#{0}}}}}{1}{{{{/{0}}}}}".format(field_name, body)


def split_field(field_name, separator="|"):
    must_string(field_name, "field name")
    must_string(separator, "separator")
    separator = html.escape(separator)
    marker = "gw-multi-value"
    return (
        '<span class="{marker}" data-separator="{separator}" data-field="{field}">'
        '<script>(function(){{var n=this;}}());</script>'
        "</span>"
    ).format(marker=marker, separator=separator, field=html.escape(field_name))


def word_block(field_names):
    term = anki_field(field_names["term"])
    extra = ""
    if field_names.get("article"):
        article = anki_field(field_names["article"])
        extra = conditional(field_names["article"], '<span class="gw-article">' + article + '</span> ') 
    audio = None
    if field_names.get("term_audio"):
        audio = conditional(field_names["term_audio"],
            '<button class="gw-audio-button" type="button" data-audio-field="' + html.escape(field_names["term_audio"]) + '" aria-label="Play term audio">🔊</button>'
            '<span class="gw-audio-source" hidden>' + anki_field(field_names["term_audio"]) + '</span>')
    return '<div class="gw-term-line">' + extra + term + (' ' + audio if audio else '') + '</div>'


def build_templates(config):
    must_mapping(config, "config")
    fields = config.get("fields")
    must_mapping(fields, "fields")
    for key in ("term", "definition", "context", "examples"):
        if key not in fields:
            raise ValueError(f"Missing required field mapping '{key}'")

    term_field = fields["term"]
    definition_field = fields["definition"]
    context_field = fields["context"]
    example_field = fields["examples"]

    must_string(term_field, "fields.term")
    must_string(definition_field, "fields.definition")
    must_string(context_field, "fields.context")
    must_string(example_field, "fields.examples")

    term_audio = fields.get("term_audio")
    example_audio = fields.get("example_audio")

    has_term_audio = bool(term_audio)
    has_example_audio = bool(example_audio)

    front = '''<main class="gw-card" data-direction="term-definition">
  <header class="gw-meta"><span class="gw-brand">GW</span></header>
  <section class="gw-card-content">
    <div class="gw-slot gw-term-slot">
      <h1 class="gw-term" lang="auto">{term_html}</h1>
      {term_audio_html}
    </div>
    <div class="gw-slot gw-definition-slot gw-slot-placeholder" aria-hidden="true"></div>
    <div class="gw-slot gw-context-slot gw-slot-placeholder" aria-hidden="true"></div>
    <div class="gw-slot gw-example-slot gw-slot-placeholder" aria-hidden="true"></div>
  </section>
</main>
'''.format(
        term_html=anki_field(term_field),
        term_audio_html=(conditional(term_audio,
            '<button class="gw-audio-button" type="button" aria-label="Play term audio">🔊</button>'
            '<span class="gw-audio-source" hidden>' + anki_field(term_audio) + '</span>') if has_term_audio else '')
    )

    back = '''<main class="gw-card" data-direction="term-definition">
  <header class="gw-meta"><span class="gw-brand">GW</span></header>
  <section class="gw-card-content">
    <div class="gw-slot gw-term-slot">
      <h1 class="gw-term" lang="auto">{term_html}</h1>
      {term_audio_html}
    </div>
    <div class="gw-slot gw-definition-slot"><p class="gw-definition" lang="auto">{definition_html}</p></div>
    <div class="gw-slot gw-context-slot">{context_html}</div>
    <div class="gw-slot gw-example-slot">{example_html}</div>
  </section>
</main>
'''.format(
        term_html=anki_field(term_field),
        term_audio_html=(conditional(term_audio,
            '<button class="gw-audio-button" type="button" aria-label="Play term audio">🔊</button>'
            '<span class="gw-audio-source" hidden>' + anki_field(term_audio) + '</span>') if has_term_audio else ''),
        definition_html=anki_field(definition_field),
        context_html=conditional(context_field, '<section class="gw-context"><p>' + anki_field(context_field) + '</p></section>'),
        example_html=conditional(example_field,
            '<section class="gw-example" lang="auto"><div class="gw-example-line"><p class="gw-multi" data-field="' + html.escape(example_field) + '">' + anki_field(example_field) + '</p>'
            + (conditional(example_audio, '<div class="gw-audio-control"><button class="gw-audio-button" type="button" aria-label="Play example audio">🔊</button><span class="gw-audio-source" hidden>' + anki_field(example_audio) + '</span></div>') if has_example_audio else '')
            + '</div></section>')
    )

    script = '''<script>
(function () {
  function play(control) {
    var link = control && control.querySelector('.gw-audio-source .replay-button, .gw-audio-source .soundLink, .gw-audio-source a, .gw-audio-source button');
    if (link) { link.click(); return; }
    var media = control && control.querySelector('.gw-audio-source audio');
    if (media) { try { media.currentTime = 0; } catch (error) {} var result = media.play(); if (result && result.catch) result.catch(function () {}); }
  }
  document.querySelectorAll('.gw-audio-button').forEach(function (button) {
    button.addEventListener('click', function () { play(button.parentElement); });
  });
  window.userJs1 = function () { play(document.querySelector('.gw-term-slot')); };
})();
</script>
'''

    css = '''body { background: #f4efe7; color: #233; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }
.card { margin: 0; padding: 18px; background: #f4efe7; }
.gw-card { width: min(820px, 100%); margin: 0 auto; background: #fffdf9; border: 1px solid #d8d0c3; border-top: 4px solid #2f7a72; border-radius: 14px; overflow: hidden; }
.gw-meta { padding: 12px 16px; border-bottom: 1px solid #e5ddd0; background: #f8f5ef; }
.gw-brand { color: #2f7a72; font-size: 11px; font-weight: 800; letter-spacing: .12em; }
.gw-card-content { min-height: 540px; padding: 18px; display: grid; grid-template-rows: minmax(160px, 1fr) minmax(86px, auto) minmax(76px, auto) minmax(170px, auto); gap: 12px; }
.gw-slot { min-width: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; }
.gw-slot-placeholder { visibility: hidden; }
.gw-term { margin: 0; color: #1d2b2a; font-size: clamp(34px, 7vw, 56px); line-height: 1.08; }
.gw-definition { margin: 0; color: #4c5d5d; font-size: clamp(18px, 4vw, 24px); }
.gw-context { width: 100%; max-width: 640px; color: #697574; font-size: 16px; }
.gw-example { box-sizing: border-box; width: 100%; max-width: 640px; padding: 16px 18px; border: 1px solid #d4d0c8; border-left: 4px solid #aeb5b2; border-radius: 10px; background: #f3f3f1; text-align: left; }
.gw-example-line { display: flex; align-items: center; gap: 10px; }
.gw-multi { flex: 1; margin: 0; }
.gw-audio-button { width: 42px; height: 42px; padding: 0; border: 1px solid #c9c4ba; border-radius: 50%; background: #f8f5ef; color: #233; font: 20px/1 sans-serif; cursor: pointer; }
.gw-audio-source { display: none !important; }
@media (max-width: 500px) { .card { padding: 10px; } .gw-card-content { min-height: 500px; padding: 14px; } }
'''

    return front + script, back + script, css


def main():
    parser = argparse.ArgumentParser(description="Generate simple Anki card templates from JSON configuration")
    parser.add_argument("config", type=Path)
    parser.add_argument("--output", type=Path, default=Path("generated"))
    args = parser.parse_args()

    with args.config.open("r", encoding="utf-8") as handle:
        config = json.load(handle)

    front, back, css = build_templates(config)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "front.html").write_text(front, encoding="utf-8")
    (args.output / "back.html").write_text(back, encoding="utf-8")
    (args.output / "style.css").write_text(css, encoding="utf-8")

    fields = config["fields"]
    field_lines = ["# Required Anki fields", ""]
    for name in ("term", "definition", "context", "examples", "term_audio", "example_audio"):
        if fields.get(name):
            field_lines.append("- " + fields[name])

    (args.output / "FIELDS.md").write_text("\n".join(field_lines) + "\n", encoding="utf-8")
    print("Generated templates in", args.output)


if __name__ == "__main__":
    main()
