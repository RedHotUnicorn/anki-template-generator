#!/usr/bin/env python3

import argparse
import json
from pathlib import Path


def must_mapping(value, name):
    if not isinstance(value, dict):
        raise ValueError("'{}' must be a JSON object".format(name))


def must_string(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("'{}' must be a non-empty string".format(name))


def anki_field(name):
    must_string(name, "Anki field name")
    return "{{{{{}}}}}".format(name)


def conditional(name, body):
    must_string(name, "Anki field name")
    return "{{{{#{0}}}}}{1}{{{{/{0}}}}}".format(name, body)


def validate_config(config):
    must_mapping(config, "config")
    fields = config.get("fields")
    must_mapping(fields, "fields")

    required = ("term", "definition", "context", "examples_json")
    missing = [name for name in required if name not in fields]
    if missing:
        raise ValueError("Missing required field mappings: " + ", ".join(missing))

    for name in required:
        must_string(fields[name], "fields." + name)

    for name in ("term_audio", "article"):
        if fields.get(name) is not None:
            must_string(fields[name], "fields." + name)

    if not isinstance(config.get("random_example", True), bool):
        raise ValueError("'random_example' must be true or false")


def audio_control(field_name=None):
    if field_name:
        return (
            conditional(field_name,
                '<div class="gw-audio-control gw-term-audio">'
                '<button class="gw-audio-button" type="button" data-audio-role="term" aria-label="Play term audio">🔊</button>'
                '<span class="gw-audio-source" hidden>' + anki_field(field_name) + '</span>'
                '</div>')
        )
    return ''


def build_templates(config):
    validate_config(config)
    fields = config["fields"]

    term = fields["term"]
    definition = fields["definition"]
    context = fields["context"]
    examples_json = fields["examples_json"]
    term_audio = fields.get("term_audio")
    article = fields.get("article")
    random_example = config.get("random_example", True)

    term_value = anki_field(term)
    if article:
        term_value = conditional(article, '<span class="gw-article">' + anki_field(article) + '</span> ') + term_value

    front = '''<main class="gw-card" data-direction="term">
  <header class="gw-meta"><span class="gw-brand">GW</span></header>
  <section class="gw-card-content">
    <div class="gw-slot gw-term-slot">
      <h1 class="gw-term" lang="auto">{term}</h1>
      {term_audio}
    </div>
    <div class="gw-slot gw-definition-slot gw-slot-placeholder" aria-hidden="true"></div>
    <div class="gw-slot gw-context-slot gw-slot-placeholder" aria-hidden="true"></div>
    <div class="gw-slot gw-example-slot gw-slot-placeholder" aria-hidden="true"></div>
  </section>
</main>
'''.format(term=term_value, term_audio=audio_control(term_audio))

    back = '''<main class="gw-card" data-direction="term">
  <header class="gw-meta"><span class="gw-brand">GW</span></header>
  <section class="gw-card-content">
    <div class="gw-slot gw-term-slot">
      <h1 class="gw-term" lang="auto">{term}</h1>
      {term_audio}
    </div>
    <div class="gw-slot gw-definition-slot">
      <p class="gw-definition" lang="auto">{definition}</p>
    </div>
    <div class="gw-slot gw-context-slot">
      {context}
    </div>
    <div class="gw-slot gw-example-slot">
      {examples_json}
      <section class="gw-example gw-random-example" lang="auto">
        <div class="gw-example-line">
          <p class="gw-example-text"></p>
          <div class="gw-audio-control gw-example-audio" hidden>
            <button class="gw-audio-button" type="button" data-audio-role="example" aria-label="Play example audio">🔊</button>
          </div>
        </div>
        <p class="gw-example-translation" lang="auto"></p>
      </section>
    </div>
  </section>
</main>
'''.format(
        term=term_value,
        term_audio=audio_control(term_audio),
        definition=anki_field(definition),
        context=conditional(context, '<section class="gw-context"><p>' + anki_field(context) + '</p></section>'),
        examples_json='<span class="gw-examples-json" hidden>' + anki_field(examples_json) + '</span>'
    )

    script = '''<script>
(function () {
  function playTerm(control) {
    var source = control && control.querySelector('.gw-audio-source');
    if (!source) return;
    var link = source.querySelector('.replay-button, .soundLink, a, button');
    if (link) { link.click(); return; }
    var media = source.querySelector('audio');
    if (media) {
      try { media.currentTime = 0; } catch (error) {}
      var result = media.play();
      if (result && result.catch) result.catch(function () {});
    }
  }

  function playExample(filename) {
    if (!filename) return;
    if (typeof pycmd === 'function') {
      pycmd('play:a:' + filename);
      return;
    }
    var media = document.createElement('audio');
    media.src = '_anki_media/' + encodeURIComponent(filename);
    media.play().catch(function () {});
  }

  document.querySelectorAll('.gw-audio-button').forEach(function (button) {
    button.addEventListener('click', function () {
      if (button.dataset.audioRole === 'term') playTerm(button.closest('.gw-term-slot'));
    });
  });

  var term = document.querySelector('.gw-term');
  window.userJs1 = function () {
    playTerm(document.querySelector('.gw-term-slot'));
  };

  var jsonNode = document.querySelector('.gw-examples-json');
  var examplePanel = document.querySelector('.gw-random-example');
  if (!jsonNode || !examplePanel) return;

  var raw = jsonNode.textContent.trim();
  var examples = [];
  try { examples = JSON.parse(raw); } catch (error) { return; }
  if (!Array.isArray(examples) || !examples.length) return;

  for (var i = 0; i < examples.length; i += 1) {
    if (!examples[i] || typeof examples[i].de !== 'string') return;
  }

  var key = 'anki-template-generator:examples:' + (term ? term.textContent.trim() : 'card');
  var index = 0;
  if (%s) {
    try {
      var stored = sessionStorage.getItem(key);
      if (stored !== null && Number.isInteger(Number(stored))) index = Number(stored) % examples.length;
      else { index = Math.floor(Math.random() * examples.length); sessionStorage.setItem(key, String(index)); }
    } catch (error) { index = Math.floor(Math.random() * examples.length); }
  }

  var selected = examples[index];
  examplePanel.querySelector('.gw-example-text').textContent = selected.de;
  var translation = examplePanel.querySelector('.gw-example-translation');
  translation.textContent = selected.native || '';
  translation.hidden = !selected.native;

  if (selected.audio) {
    var audioControl = examplePanel.querySelector('.gw-example-audio');
    var audioButton = audioControl.querySelector('.gw-audio-button');
    audioControl.hidden = false;
    audioButton.onclick = function () { playExample(selected.audio); };
  }
})();
</script>
''' % ('true' if random_example else 'false')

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
.gw-example-text { flex: 1; margin: 0; }
.gw-example-translation { margin: 8px 0 0; color: #697574; }
.gw-audio-control { display: inline-flex; }
.gw-audio-button { width: 42px; height: 42px; padding: 0; border: 1px solid #c9c4ba; border-radius: 50%; background: #f8f5ef; color: #233; font: 20px/1 sans-serif; cursor: pointer; }
.gw-audio-source { display: none !important; }
@media (max-width: 500px) { .card { padding: 10px; } .gw-card-content { min-height: 500px; padding: 14px; } }
'''

    return front, back + script, css


def main():
    parser = argparse.ArgumentParser(description="Generate JSON-configured Anki card templates")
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
    lines = ["# Required Anki fields", ""]
    for name in ("term", "article", "term_audio", "definition", "context", "examples_json"):
        if fields.get(name):
            lines.append("- `{}`".format(fields[name]))
    (args.output / "FIELDS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Generated templates in", args.output)


if __name__ == "__main__":
    main()
