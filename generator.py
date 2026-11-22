#!/usr/bin/env python3

import argparse
import json
import sys
from pathlib import Path


SUPPORTED_TYPES = {"plain_text", "plain_text_list", "term", "examples"}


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

    for key in ("term", "definition"):
        if key not in fields:
            raise ValueError("Missing required field mapping '{}'".format(key))

    for key in ("term", "definition"):
        must_mapping(fields[key], "fields." + key)
        must_string(fields[key].get("field"), "fields." + key + ".field")
        must_string(fields[key].get("type"), "fields." + key + ".type")

    term_type = fields["term"]["type"]
    definition_type = fields["definition"]["type"]

    if term_type not in ("plain_text", "term"):
        raise ValueError("Unsupported term type '{}'; use plain_text or term".format(term_type))
    if definition_type not in ("plain_text", "plain_text_list"):
        raise ValueError("Unsupported definition type '{}'; use plain_text or plain_text_list".format(definition_type))

    for key in ("context", "examples"):
        if key in fields:
            must_mapping(fields[key], "fields." + key)
            must_string(fields[key].get("field"), "fields." + key + ".field")
            must_string(fields[key].get("type"), "fields." + key + ".type")

    if "context" in fields and fields["context"]["type"] not in ("plain_text", "plain_text_list"):
        raise ValueError("Unsupported context type; use plain_text or plain_text_list")
    if "examples" in fields and fields["examples"]["type"] != "examples":
        raise ValueError("Unsupported examples type; use examples")

    for key, descriptor in fields.items():
        if isinstance(descriptor, dict):
            field_type = descriptor.get("type")
            if field_type not in SUPPORTED_TYPES:
                raise ValueError("Unsupported field type '{}' for '{}'".format(field_type, key))

    if not isinstance(config.get("random_example", True), bool):
        raise ValueError("'random_example' must be true or false")


def validate_card_data(config, card):
    must_mapping(card, "card")
    fields = config["fields"]
    errors = []

    def field_name(key):
        descriptor = fields[key]
        return descriptor["field"] if isinstance(descriptor, dict) else descriptor

    term_name = field_name("term")
    definition_name = field_name("definition")

    if term_name not in card:
        errors.append("Missing required field '{}'".format(term_name))
    else:
        term = card[term_name]
        term_type = fields["term"]["type"]
        if term_type == "term":
            must_mapping(term, term_name)
            if "text" not in term or not isinstance(term["text"], str) or not term["text"].strip():
                errors.append("'{}.text' must be a non-empty string".format(term_name))
            if term.get("audio") is not None and not isinstance(term["audio"], str):
                errors.append("'{}.audio' must be a filename string or null".format(term_name))
        elif not isinstance(term, str) or not term.strip():
            errors.append("'{}' must be a non-empty plain text string".format(term_name))

    if definition_name not in card:
        errors.append("Missing required field '{}'".format(definition_name))
    else:
        definition = card[definition_name]
        definition_type = fields["definition"]["type"]
        if definition_type == "plain_text_list":
            if not isinstance(definition, list) or not definition:
                errors.append("'{}' must be a non-empty JSON array".format(definition_name))
            elif any(not isinstance(item, str) or not item.strip() for item in definition):
                errors.append("Every '{}' item must be a non-empty string".format(definition_name))
        elif not isinstance(definition, str) or not definition.strip():
            errors.append("'{}' must be a non-empty plain text string".format(definition_name))

    if "context" in fields:
        context_name = field_name("context")
        if context_name in card:
            context = card[context_name]
            if fields["context"]["type"] == "plain_text_list":
                if not isinstance(context, list) or any(not isinstance(item, str) or not item.strip() for item in context):
                    errors.append("'{}' must be an array of non-empty strings".format(context_name))
            elif not isinstance(context, str):
                errors.append("'{}' must be a plain text string".format(context_name))

    if "examples" in fields:
        examples_name = field_name("examples")
        if examples_name in card:
            examples = card[examples_name]
            if not isinstance(examples, list):
                errors.append("'{}' must be a JSON array".format(examples_name))
            else:
                for index, example in enumerate(examples):
                    if not isinstance(example, dict):
                        errors.append("'{}[{}]' must be a JSON object".format(examples_name, index))
                        continue
                    if not isinstance(example.get("text"), str) or not example["text"].strip():
                        errors.append("'{}[{}].text' must be a non-empty string".format(examples_name, index))
                    if example.get("translation") is not None and not isinstance(example["translation"], str):
                        errors.append("'{}[{}].translation' must be a string or null".format(examples_name, index))
                    if example.get("audio") is not None and not isinstance(example["audio"], str):
                        errors.append("'{}[{}].audio' must be a filename string or null".format(examples_name, index))

    if errors:
        raise ValueError("; ".join(errors))
    return True


def audio_control(source_field):
    if not source_field:
        return ""
    return conditional(source_field,
        '<div class="gw-audio-control gw-term-audio">'
        '<button class="gw-audio-button" type="button" data-audio-role="term" aria-label="Play term audio">🔊</button>'
        '<span class="gw-audio-source" hidden>' + anki_field(source_field) + '</span>'
        '</div>')


def build_templates(config):
    validate_config(config)
    fields = config["fields"]

    term_field = fields["term"]["field"]
    term_type = fields["term"]["type"]
    definition_field = fields["definition"]["field"]
    definition_type = fields["definition"]["type"]
    term_audio = fields["term"].get("audio_field")

    context_field = fields.get("context", {}).get("field")
    context_type = fields.get("context", {}).get("type")
    examples_field = fields.get("examples", {}).get("field")
    random_example = config.get("random_example", True)

    if term_type == "term":
        term_rendered = '<span class="gw-term-json" hidden>' + anki_field(term_field) + '</span><h1 class="gw-term"></h1>'
    else:
        term_rendered = '<h1 class="gw-term" lang="auto">' + anki_field(term_field) + '</h1>'

    term_audio_html = audio_control(term_audio)

    if definition_type == "plain_text_list":
        definition_rendered = '<span class="gw-definition-json" hidden>' + anki_field(definition_field) + '</span><div class="gw-definition-list"></div>'
    else:
        definition_rendered = '<p class="gw-definition" lang="auto">' + anki_field(definition_field) + '</p>'

    if context_field:
        if context_type == "plain_text_list":
            context_rendered = '<span class="gw-context-json" hidden>' + anki_field(context_field) + '</span><div class="gw-context-list"></div>'
        else:
            context_rendered = conditional(context_field, '<section class="gw-context"><p>' + anki_field(context_field) + '</p></section>')
    else:
        context_rendered = ""

    if examples_field:
        examples_rendered = (
            '<span class="gw-examples-json" hidden>' + anki_field(examples_field) + '</span>'
            '<section class="gw-example gw-random-example" lang="auto"><div class="gw-example-line">'
            '<p class="gw-example-text"></p><div class="gw-audio-control gw-example-audio" hidden>'
            '<button class="gw-audio-button" type="button" data-audio-role="example" aria-label="Play example audio">🔊</button>'
            '</div></div><p class="gw-example-translation" lang="auto"></p></section>'
        )
    else:
        examples_rendered = ""

    front = '''<main class="gw-card" data-direction="term"><header class="gw-meta"><span class="gw-brand">GW</span></header><section class="gw-card-content"><div class="gw-slot gw-term-slot">{term}{audio}</div><div class="gw-slot gw-definition-slot gw-slot-placeholder" aria-hidden="true"></div><div class="gw-slot gw-context-slot gw-slot-placeholder" aria-hidden="true"></div><div class="gw-slot gw-example-slot gw-slot-placeholder" aria-hidden="true"></div></section></main>'''.format(term=term_rendered, audio=term_audio_html)

    back = '''<main class="gw-card" data-direction="term"><header class="gw-meta"><span class="gw-brand">GW</span></header><section class="gw-card-content"><div class="gw-slot gw-term-slot">{term}{audio}</div><div class="gw-slot gw-definition-slot">{definition}</div><div class="gw-slot gw-context-slot">{context}</div><div class="gw-slot gw-example-slot">{examples}</div></section></main>'''.format(term=term_rendered, audio=term_audio_html, definition=definition_rendered, context=context_rendered, examples=examples_rendered)

    script = '''<script>
(function () {
  function playTerm(control) { var source = control && control.querySelector('.gw-audio-source'); if (!source) return; var link = source.querySelector('.replay-button, .soundLink, a, button'); if (link) { link.click(); return; } var media = source.querySelector('audio'); if (media) { try { media.currentTime = 0; } catch (error) {} var result = media.play(); if (result && result.catch) result.catch(function () {}); } }
  function playFile(filename) { if (!filename) return; if (typeof pycmd === 'function') { pycmd('play:a:' + filename); return; } var media = document.createElement('audio'); media.src = '_anki_media/' + encodeURIComponent(filename); media.play().catch(function () {}); }
  document.querySelectorAll('.gw-audio-button').forEach(function (button) { button.addEventListener('click', function () { if (button.dataset.audioRole === 'term') playTerm(button.closest('.gw-term-slot')); }); });
  window.userJs1 = function () { playTerm(document.querySelector('.gw-term-slot')); };
  function parseJson(node) { if (!node) return null; try { return JSON.parse(node.textContent.trim()); } catch (error) { return null; } }
  function renderPlainTextList(node, data) { if (!node || !Array.isArray(data)) return; node.innerHTML = ''; data.forEach(function (value) { if (typeof value !== 'string') return; var item = document.createElement('p'); item.textContent = value; node.appendChild(item); }); }
  var termJsonNode = document.querySelector('.gw-term-json'); var termData = parseJson(termJsonNode);
  if (termJsonNode && termData && typeof termData.text === 'string') document.querySelectorAll('.gw-term').forEach(function (node) { node.textContent = termData.text; });
  renderPlainTextList(document.querySelector('.gw-definition-list'), parseJson(document.querySelector('.gw-definition-json')));
  renderPlainTextList(document.querySelector('.gw-context-list'), parseJson(document.querySelector('.gw-context-json')));
  var examples = parseJson(document.querySelector('.gw-examples-json')); var examplePanel = document.querySelector('.gw-random-example');
  if (!Array.isArray(examples) || !examples.length || !examplePanel) return;
  var valid = examples.every(function (item) { return item && typeof item.text === 'string'; }); if (!valid) return;
  var term = document.querySelector('.gw-term'); var key = 'anki-template-generator:examples:' + (term ? term.textContent.trim() : 'card'); var index = 0;
  if (%s) { try { var stored = sessionStorage.getItem(key); if (stored !== null && Number.isInteger(Number(stored))) index = Number(stored) % examples.length; else { index = Math.floor(Math.random() * examples.length); sessionStorage.setItem(key, String(index)); } } catch (error) { index = Math.floor(Math.random() * examples.length); } }
  var selected = examples[index]; examplePanel.querySelector('.gw-example-text').textContent = selected.text;
  var translation = examplePanel.querySelector('.gw-example-translation'); translation.textContent = selected.translation || ''; translation.hidden = !selected.translation;
  if (selected.audio) { var audioControl = examplePanel.querySelector('.gw-example-audio'); var audioButton = audioControl.querySelector('.gw-audio-button'); audioControl.hidden = false; audioButton.onclick = function () { playFile(selected.audio); }; }
  if (termData && termData.audio) document.querySelectorAll('.gw-term-slot .gw-audio-button').forEach(function (button) { button.onclick = function () { playFile(termData.audio); }; });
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
.gw-slot-placeholder { visibility: hidden; }.gw-term { margin: 0; color: #1d2b2a; font-size: clamp(34px, 7vw, 56px); line-height: 1.08; }
.gw-definition, .gw-definition-list p { margin: 4px 0; color: #4c5d5d; font-size: clamp(18px, 4vw, 24px); }.gw-definition-list, .gw-context-list { width: 100%; }
.gw-context-list p { margin: 4px 0; color: #697574; }.gw-example { box-sizing: border-box; width: 100%; max-width: 640px; padding: 16px 18px; border: 1px solid #d4d0c8; border-left: 4px solid #aeb5b2; border-radius: 10px; background: #f3f3f1; text-align: left; }
.gw-example-line { display: flex; align-items: center; gap: 10px; }.gw-example-text { flex: 1; margin: 0; }.gw-example-translation { margin: 8px 0 0; color: #697574; }
.gw-audio-control { display: inline-flex; }.gw-audio-button { width: 42px; height: 42px; padding: 0; border: 1px solid #c9c4ba; border-radius: 50%; background: #f8f5ef; color: #233; font: 20px/1 sans-serif; cursor: pointer; }.gw-audio-source { display: none !important; }
@media (max-width: 500px) { .card { padding: 10px; } .gw-card-content { min-height: 500px; padding: 14px; } }
'''

    return front, back + script, css


def main():
    parser = argparse.ArgumentParser(description="Generate and validate JSON-configured Anki card templates")
    subparsers = parser.add_subparsers(dest="command", required=True)

    generate_parser = subparsers.add_parser("generate")
    generate_parser.add_argument("config", type=Path)
    generate_parser.add_argument("--output", type=Path, default=Path("generated"))

    validate_parser = subparsers.add_parser("validate")
    validate_parser.add_argument("config", type=Path)
    validate_parser.add_argument("card", type=Path)

    args = parser.parse_args()

    with args.config.open("r", encoding="utf-8") as handle:
        config = json.load(handle)
    validate_config(config)

    if args.command == "validate":
        with args.card.open("r", encoding="utf-8") as handle:
            card = json.load(handle)
        validate_card_data(config, card)
        print("Card data is valid")
        return

    front, back, css = build_templates(config)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "front.html").write_text(front, encoding="utf-8")
    (args.output / "back.html").write_text(back, encoding="utf-8")
    (args.output / "style.css").write_text(css, encoding="utf-8")

    lines = ["# Required Anki fields", "", "- term", "- definition"]
    for key, descriptor in config["fields"].items():
        if isinstance(descriptor, dict) and descriptor.get("field"):
            lines.append("- `{}` — type: `{}`".format(descriptor["field"], descriptor["type"]))
    (args.output / "FIELDS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Generated templates in", args.output)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, json.JSONDecodeError, OSError) as error:
        print("Error: {}".format(error), file=sys.stderr)
        raise SystemExit(1)
