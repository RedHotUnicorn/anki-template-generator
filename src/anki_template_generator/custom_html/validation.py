"""Validation for Anki syntax in user-authored Custom HTML."""

import re

CUSTOM_HTML_FILTERS = {"cloze", "furigana", "hint", "kanji", "text", "type"}
CUSTOM_HTML_SPECIAL_FIELDS = {
    "Card", "CardFlag", "Deck", "FrontSide", "Subdeck", "Tags", "Type",
}
CUSTOM_HTML_TOKEN_RE = re.compile(r"\{\{(.*?)\}\}", re.DOTALL)
CUSTOM_HTML_TTS_RE = re.compile(r"^tts\s+[^:]+:(.+)$", re.DOTALL)


def validate_custom_html(config, template_name, template, field_names):
    errors = []
    warnings = []
    stack = []
    token_starts = set()
    token_closings = set()
    declared_fields = set(field_names)
    folded_fields = {}
    for name in field_names:
        folded_fields.setdefault(name.casefold(), []).append(name)

    def line_at(position):
        return template.count("\n", 0, position) + 1

    def issue(message, position, warning=False):
        target = warnings if warning else errors
        target.append("{}:{}: {}".format(template_name, line_at(position), message))

    def resolve_field(name, position):
        if name in declared_fields or name in CUSTOM_HTML_SPECIAL_FIELDS:
            if name == "FrontSide" and template_name == "front.html":
                issue("FrontSide is only allowed in back.html", position)
            return
        case_matches = folded_fields.get(name.casefold(), [])
        if case_matches:
            issue(
                "field {!r} has incorrect case; use {!r}".format(name, case_matches[0]),
                position,
            )
        else:
            issue("unknown field {!r}".format(name), position)

    for match in CUSTOM_HTML_TOKEN_RE.finditer(template):
        token_starts.add(match.start())
        token_closings.add(match.end() - 2)
        expression = match.group(1).strip()
        if not expression:
            issue("empty Anki template expression", match.start(), warning=True)
            continue

        if expression.startswith(("#", "^")):
            field_name = expression[1:].strip()
            if not field_name:
                issue("conditional block has no field name", match.start())
            else:
                resolve_field(field_name, match.start())
                stack.append((field_name, match.start()))
            continue

        if expression.startswith("/"):
            field_name = expression[1:].strip()
            if not field_name:
                issue("conditional closing block has no field name", match.start())
            elif not stack:
                issue("unexpected closing block for {!r}".format(field_name), match.start())
            elif stack[-1][0] != field_name:
                issue(
                    "closing block for {!r} does not match open block for {!r}".format(
                        field_name, stack[-1][0]
                    ),
                    match.start(),
                )
            else:
                stack.pop()
            continue

        if expression in CUSTOM_HTML_SPECIAL_FIELDS:
            resolve_field(expression, match.start())
            continue
        if expression in declared_fields:
            continue

        tts_match = CUSTOM_HTML_TTS_RE.fullmatch(expression)
        if tts_match:
            resolve_field(tts_match.group(1).strip(), match.start())
            continue

        if ":" in expression:
            filters, field_name = expression.rsplit(":", 1)
            filter_names = [name.strip() for name in filters.split(":")]
            if all(name in CUSTOM_HTML_FILTERS for name in filter_names):
                resolve_field(field_name.strip(), match.start())
            else:
                issue(
                    "unrecognized Anki template syntax {!r}".format(expression),
                    match.start(),
                    warning=True,
                )
            continue

        if re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_ -]*", expression):
            resolve_field(expression, match.start())
        else:
            issue(
                "unrecognized Anki template syntax {!r}".format(expression),
                match.start(),
                warning=True,
            )

    for opening in re.finditer(r"\{\{", template):
        if opening.start() not in token_starts:
            issue("unclosed Anki template expression", opening.start(), warning=True)
    for closing in re.finditer(r"\}\}", template):
        if closing.start() not in token_closings:
            issue("unmatched Anki template closing braces", closing.start(), warning=True)

    for field_name, position in stack:
        issue("unclosed conditional block for {!r}".format(field_name), position)

    if errors:
        raise ValueError("; ".join(errors))
    return warnings
