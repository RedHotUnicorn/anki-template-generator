#!/usr/bin/env python3

import argparse
import csv
import json
import re
import sys
from pathlib import Path

SCHEMA_VERSION = 1
FIELD_TYPES = {"text", "image", "audio", "cloze"}
SIDES = {"front", "back", "both"}
FIELD_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
CLOZE_OPEN_RE = re.compile(r"\{\{c([1-9][0-9]*)::")


def must_mapping(value, name):
    if not isinstance(value, dict):
        raise ValueError("'{}' must be a JSON object".format(name))


def must_string(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("'{}' must be a non-empty string".format(name))


def validate_config(config):
    must_mapping(config, "config")
    if config.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("'schema_version' must be {}".format(SCHEMA_VERSION))
    note_type = config.get("note_type")
    if note_type not in ("basic", "basic_reversed", "cloze"):
        raise ValueError("'note_type' must be basic, basic_reversed, or cloze")
    fields = config.get("fields")
    if not isinstance(fields, list) or not fields:
        raise ValueError("'fields' must be a non-empty array")

    names = set()
    cloze_fields = []
    visible_sides = set()
    for index, field in enumerate(fields):
        label = "fields[{}]".format(index)
        must_mapping(field, label)
        name = field.get("name")
        must_string(name, label + ".name")
        if not FIELD_NAME_RE.fullmatch(name):
            raise ValueError("'{}.name' must contain only letters, digits, and underscores, and start with a letter".format(label))
        if name in names:
            raise ValueError("Duplicate field name '{}'".format(name))
        names.add(name)
        field_type = field.get("type")
        if field_type not in FIELD_TYPES:
            raise ValueError("Unsupported type '{}' for '{}'".format(field_type, name))
        if not isinstance(field.get("required", False), bool):
            raise ValueError("'{}.required' must be true or false".format(label))
        side = field.get("side", "both" if field_type == "cloze" else "back")
        if side not in SIDES:
            raise ValueError("'{}.side' must be front, back, or both".format(label))
        if field_type == "cloze":
            cloze_fields.append(field)
        else:
            visible_sides.update(("front", "back") if side == "both" else (side,))
        if "lang" in field:
            must_string(field["lang"], label + ".lang")
            if any(char in field["lang"] for char in '"<>'):
                raise ValueError("'{}.lang' must be a language tag".format(label))

    if note_type == "cloze":
        if len(cloze_fields) != 1:
            raise ValueError("A cloze note type requires exactly one field with type 'cloze'")
    elif cloze_fields:
        raise ValueError("Fields with type 'cloze' can only be used with note_type 'cloze'")
    elif not {"front", "back"}.issubset(visible_sides):
        raise ValueError("Basic note types need at least one field on both front and back")
    return True


def parse_cloze_deletions(value):
    numbers = []
    position = 0
    while True:
        start = value.find("{{c", position)
        if start == -1:
            return numbers
        opening = CLOZE_OPEN_RE.match(value, start)
        if opening is None:
            raise ValueError("malformed cloze marker")
        body_start = opening.end()
        end = value.find("}}", body_start)
        nested_open = value.find("{{", body_start, end if end != -1 else len(value))
        if end == -1 or nested_open != -1:
            raise ValueError("unclosed or nested cloze marker")
        body = value[body_start:end]
        answer, separator, hint = body.partition("::")
        if not answer.strip():
            raise ValueError("cloze answer must not be empty")
        if separator and not hint.strip():
            raise ValueError("cloze hint must not be empty when provided")
        numbers.append(int(opening.group(1)))
        position = end + 2


def validate_filename(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("'{}' must be a non-empty media filename".format(name))
    path = Path(value)
    if path.name != value or value in (".", ".."):
        raise ValueError("'{}' must be a filename, not a path".format(name))


def validate_card_data(config, card, media_dir=None):
    must_mapping(card, "card")
    errors = []
    allowed_names = {field["name"] for field in config["fields"]}
    unknown_names = sorted(set(card) - allowed_names)
    if unknown_names:
        errors.append("Unknown field(s): {}".format(", ".join(unknown_names)))

    for field in config["fields"]:
        name = field["name"]
        value = card.get(name)
        required = field.get("required", False)
        if value is None or value == "":
            if required:
                errors.append("Missing required field '{}'".format(name))
            continue
        field_type = field["type"]
        if field_type in ("text", "cloze"):
            if not isinstance(value, str) or not value.strip():
                errors.append("'{}' must be a non-empty string".format(name))
            elif field_type == "cloze":
                try:
                    if not parse_cloze_deletions(value):
                        errors.append("'{}' must contain at least one valid Anki cloze deletion, e.g. {{c1::answer}}".format(name))
                except ValueError as error:
                    errors.append("'{}' has {}".format(name, error))
        elif field_type in ("image", "audio"):
            try:
                validate_filename(value, name)
                if media_dir is not None and not (Path(media_dir) / value).is_file():
                    errors.append("Media file for '{}' not found: {}".format(name, value))
            except ValueError as error:
                errors.append(str(error))
    if errors:
        raise ValueError("; ".join(errors))
    return True


def read_card_input(path):
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".jsonl":
        cards = []
        for line_number, line in enumerate(text.splitlines(), 1):
            if not line.strip():
                continue
            try:
                card = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError("line {}: invalid JSON: {}".format(line_number, error))
            cards.append(("line {}".format(line_number), card))
        if not cards:
            raise ValueError("JSONL input contains no cards")
        return cards

    value = json.loads(text)
    if isinstance(value, list):
        return [("card {}".format(index + 1), card) for index, card in enumerate(value)]
    return [("card", value)]


def validate_card_input(config, path, media_dir=None, report=False, stream=None):
    entries = read_card_input(path)
    errors = []
    valid = 0
    output = stream or sys.stdout
    for label, card in entries:
        try:
            validate_card_data(config, card, media_dir)
            valid += 1
            if report:
                print("{}: OK".format(label), file=output)
        except ValueError as error:
            message = "{}: {}".format(label, error)
            errors.append(message)
            if report:
                print("{}: INVALID — {}".format(label, error), file=output)
    if report:
        print("{}/{} card(s) valid".format(valid, len(entries)), file=output)
        return valid, errors
    if errors:
        raise ValueError("; ".join(errors))
    return valid


def export_tsv(config, cards_path, output_path, media_dir=None):
    entries = read_card_input(cards_path)
    errors = []
    cards = []
    for label, card in entries:
        try:
            validate_card_data(config, card, media_dir)
            cards.append(card)
        except ValueError as error:
            errors.append("{}: {}".format(label, error))
    if errors:
        raise ValueError("; ".join(errors))

    names = [field["name"] for field in config["fields"]]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        handle.write("#separator:Tab\n")
        handle.write("#html:false\n")
        handle.write("#columns:{}\n".format("\t".join(names)))
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
        for card in cards:
            writer.writerow([card.get(name, "") or "" for name in names])
    return len(cards)


def anki_field(name):
    return "{{" + name + "}}"


def field_markup(field, cloze=False):
    name = field["name"]
    field_type = field["type"]
    lang = ' lang="{}"'.format(field["lang"]) if field.get("lang") else ""
    if field_type == "cloze" or cloze:
        content = "{{cloze:" + name + "}}"
    elif field_type == "image":
        content = '<img class="card-image" src="' + anki_field(name) + '" alt="">'
    elif field_type == "audio":
        content = "[sound:" + anki_field(name) + "]"
    else:
        content = anki_field(name)
    return '{{#' + name + '}}<div class="field field-' + name + '"' + lang + '>' + content + '</div>{{/' + name + '}}'


def fields_for_side(fields, side, include_both=True):
    result = []
    for field in fields:
        if field["type"] == "cloze":
            continue
        field_side = field.get("side", "back")
        if field_side == side or (include_both and field_side == "both"):
            result.append(field)
    return result


def render_fields(fields, side, include_both=True):
    return "\n".join(field_markup(field) for field in fields_for_side(fields, side, include_both))


def build_templates(config):
    validate_config(config)
    fields = config["fields"]
    note_type = config["note_type"]
    css = """.card {
  box-sizing: border-box;
  min-height: 70vh;
  padding: clamp(1rem, 4vw, 2.5rem);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  font-size: clamp(18px, 4.5vw, 24px);
  line-height: 1.55;
  color: #233;
  background: #f4efe7;
  text-align: center;
}
.field {
  margin: 0.75em auto;
  max-width: 860px;
  overflow-wrap: anywhere;
}
.card-image {
  max-width: 100%;
  max-height: 65vh;
  object-fit: contain;
  border-radius: 0.5rem;
}
.cloze {
  font-weight: 700;
  color: #9b3a30;
}
hr#answer {
  max-width: 860px;
  margin: 1.25em auto;
  border: 0;
  border-top: 1px solid rgba(35, 51, 51, 0.2);
}
@media (max-width: 480px) {
  .card { padding: 0.75rem; min-height: 60vh; }
}
.nightMode.card {
  color: #e8edf2;
  background: #20252b;
}
.nightMode hr#answer { border-top-color: rgba(232, 237, 242, 0.25); }
.nightMode .cloze { color: #ff8c82; }
"""
    if note_type == "cloze":
        cloze_field = next(field for field in fields if field["type"] == "cloze")
        cloze_markup = field_markup(cloze_field, cloze=True)
        front_extra = render_fields(fields, "front")
        back_extra = render_fields(fields, "back")
        front = cloze_markup + ("\n" + front_extra if front_extra else "")
        back = cloze_markup + "<hr id=answer>" + ("\n" + back_extra if back_extra else "")
        return {"front.html": front, "back.html": back, "style.css": css}

    front_fields = render_fields(fields, "front")
    back_fields = render_fields(fields, "back")
    back_only = render_fields(fields, "back", include_both=False)
    front_only = render_fields(fields, "front", include_both=False)
    templates = {
        "front.html": front_fields,
        "back.html": "{{FrontSide}}<hr id=answer>" + back_only,
        "style.css": css,
    }
    if note_type == "basic_reversed":
        templates["reverse_front.html"] = back_fields
        templates["reverse_back.html"] = "{{FrontSide}}<hr id=answer>" + front_only
    return templates


def export_apkg(config, cards_path, output_path, media_dir=None, deck_name=None):
    try:
        import genanki
    except ImportError as error:
        raise ValueError("genanki is required; install it with 'pip install -r requirements.txt'") from error

    entries = read_card_input(cards_path)
    cards = []
    errors = []
    for label, card in entries:
        try:
            validate_card_data(config, card, media_dir)
            cards.append(card)
        except ValueError as error:
            errors.append("{}: {}".format(label, error))
    if errors:
        raise ValueError("; ".join(errors))

    templates = build_templates(config)
    fields = config["fields"]
    names = [field["name"] for field in fields]
    note_type = config["note_type"]

    model_id = genanki.guid_for("{}|{}".format(deck_name or "Generated Deck", "|".join(names)))
    css = templates["style.css"]

    if note_type == "cloze":
        model = genanki.Model(
            model_id,
            "{} Cloze".format(deck_name or "Generated"),
            fields=[{"name": name} for name in names],
            templates=[{"name": "Cloze", "qfmt": templates["front.html"], "afmt": templates["back.html"]}],
            css=css,
            model_type=genanki.Model.CLOZE,
        )
    else:
        model_templates = [{"name": "Card 1", "qfmt": templates["front.html"], "afmt": templates["back.html"]}]
        if note_type == "basic_reversed":
            model_templates.append({"name": "Card 2", "qfmt": templates["reverse_front.html"], "afmt": templates["reverse_back.html"]})
        model = genanki.Model(
            model_id,
            "{} Basic".format(deck_name or "Generated"),
            fields=[{"name": name} for name in names],
            templates=model_templates,
            css=css,
        )

    deck = genanki.Deck(genanki.guid_for(deck_name or "Generated Deck"), deck_name or "Generated Deck")
    media_paths = []
    media_dir_path = Path(media_dir) if media_dir is not None else None

    for card in cards:
        values = [card.get(name, "") or "" for name in names]
        note = genanki.Note(model=model, fields=values)
        deck.add_note(note)

        if media_dir_path is not None:
            for field in fields:
                if field["type"] in ("image", "audio"):
                    filename = card.get(field["name"])
                    if filename:
                        media_paths.append(str(media_dir_path / filename))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    package = genanki.Package(deck)
    package.media_files = list(dict.fromkeys(media_paths))
    package.write_to_file(str(output_path))
    return len(cards)


def main():
    parser = argparse.ArgumentParser(description="Generate and validate JSON-configured Anki card templates")
    subparsers = parser.add_subparsers(dest="command", required=True)
    generate_parser = subparsers.add_parser("generate")
    generate_parser.add_argument("config", type=Path)
    generate_parser.add_argument("--output", type=Path, default=Path("generated"))
    validate_parser = subparsers.add_parser("validate")
    validate_parser.add_argument("config", type=Path)
    validate_parser.add_argument("cards", type=Path)
    validate_parser.add_argument("--media-dir", type=Path, help="also verify referenced media files exist")
    validate_parser.add_argument("--report", action="store_true", help="report each record and continue after invalid cards")
    export_parser = subparsers.add_parser("export-tsv", help="export validated notes as Anki-importable TSV")
    export_parser.add_argument("config", type=Path)
    export_parser.add_argument("cards", type=Path)
    export_parser.add_argument("output", type=Path)
    export_parser.add_argument("--media-dir", type=Path, help="also verify referenced media files exist")
    apkg_parser = subparsers.add_parser("export-apkg", help="export a complete Anki package")
    apkg_parser.add_argument("config", type=Path)
    apkg_parser.add_argument("cards", type=Path)
    apkg_parser.add_argument("output", type=Path)
    apkg_parser.add_argument("--media-dir", type=Path, help="directory containing referenced media files")
    apkg_parser.add_argument("--deck-name", default="Generated Deck", help="name of the Anki deck")
    args = parser.parse_args()

    with args.config.open("r", encoding="utf-8") as handle:
        config = json.load(handle)
    validate_config(config)
    if args.command == "validate":
        result = validate_card_input(config, args.cards, args.media_dir, report=args.report)
        if args.report:
            valid, errors = result
            if errors:
                raise SystemExit(1)
        else:
            print("{} card(s) valid".format(result))
        return
    if args.command == "export-tsv":
        count = export_tsv(config, args.cards, args.output, args.media_dir)
        print("Exported {} note(s) to {}".format(count, args.output))
        return
    if args.command == "export-apkg":
        count = export_apkg(config, args.cards, args.output, args.media_dir, args.deck_name)
        print("Exported {} note(s) to {}".format(count, args.output))
        return

    args.output.mkdir(parents=True, exist_ok=True)
    templates = build_templates(config)
    for filename, content in templates.items():
        (args.output / filename).write_text(content, encoding="utf-8")
    lines = ["# Anki note fields", "", "Create fields in this order:", ""]
    for field in config["fields"]:
        lines.append("- `{}` — `{}`{}".format(field["name"], field["type"], " (required)" if field.get("required", False) else ""))
    lines.extend(["", "Media files must be added to Anki's collection media folder."])
    (args.output / "FIELDS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Generated templates in", args.output)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, json.JSONDecodeError, OSError) as error:
        print("Error: {}".format(error), file=sys.stderr)
        raise SystemExit(1)
