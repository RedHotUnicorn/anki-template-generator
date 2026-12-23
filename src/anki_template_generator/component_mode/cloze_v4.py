"""Static Anki-template adapters for native and randomized Cloze."""
from collections.abc import Mapping
import html
import json
import re

_FIELD_NAME_RE = re.compile(r"^(?=.*\S)[^{}<>\x00-\x1f]+$")
_COMPONENT_ID_RE = re.compile(r"^[a-z][a-z0-9_-]*$")


class ClozeRenderError(ValueError):
    """Raised when a v4 Cloze node cannot be rendered."""


def render_anki_cloze_node(node, field_content):
    """Emit Anki's native cloze filter for a declared Scalar source."""
    if not isinstance(node, Mapping) or node.get("kind") != "anki_cloze":
        raise ClozeRenderError("Native Cloze renderer requires kind 'anki_cloze'.")
    field_name = _field_name(node.get("source"))
    if _descriptor(field_content, field_name).get("shape") != "scalar":
        raise ClozeRenderError("Native Anki Cloze requires a Scalar source.")
    return "{{cloze:" + field_name + "}}"


def render_randomized_cloze_node(node, field_content, side):
    """Render a List of alternate Cloze contexts for Front selection or Back restore."""
    if not isinstance(node, Mapping) or node.get("kind") != "content":
        raise ClozeRenderError("Randomized Cloze renderer requires a Content node.")
    if node.get("render", "anki_html") != "anki_cloze":
        raise ClozeRenderError("Randomized Cloze requires render 'anki_cloze'.")
    task_id = node.get("id")
    if not isinstance(task_id, str) or not _COMPONENT_ID_RE.fullmatch(task_id):
        raise ClozeRenderError("Randomized Cloze requires a valid stable ID.")
    if side not in {"front", "back"}:
        raise ClozeRenderError("Randomized Cloze side must be 'front' or 'back'.")
    field_name = _field_name(node.get("source"))
    descriptor = _descriptor(field_content, field_name)
    if descriptor.get("shape") != "list":
        raise ClozeRenderError("Randomized Cloze requires a List source.")
    separator = descriptor.get("separator", "|")
    if not isinstance(separator, str) or not separator:
        raise ClozeRenderError("Randomized Cloze List separator must be non-empty.")
    presentation = node.get("presentation", {})
    if not isinstance(presentation, Mapping):
        raise ClozeRenderError("Randomized Cloze presentation must be an object.")
    expected = "random_one" if side == "front" else "restore"
    if presentation.get("select") != expected:
        raise ClozeRenderError("Randomized Cloze {} requires select {!r}.".format(side.title(), expected))
    if side == "front" and presentation.get("restore_on") != "back":
        raise ClozeRenderError("Randomized Cloze Front must set restore_on to 'back'.")

    config = {"id": task_id, "field": field_name, "separator": separator, "mode": expected}
    encoded = html.escape(json.dumps(config, ensure_ascii=False, separators=(",", ":")), quote=True)
    encoded = encoded.replace("{{", "&#123;&#123;").replace("}}", "&#125;&#125;")
    field = "{{" + field_name + "}}"
    cloze = "{{cloze:" + field_name + "}}"
    content = (
        '<section class="atg-v4-random-cloze atg-v4-content atg-v4-content--prompt" '
        'data-atg-v4-random-cloze data-atg-v4-random-cloze-config="{}">'.format(encoded)
        + '<template data-atg-v4-random-cloze-raw>' + field + '</template>'
        + '<template data-atg-v4-random-cloze-rendered>' + cloze + '</template>'
        + '<span hidden data-atg-v4-random-cloze-card-id>{{CardID}}</span>'
        + '<div class="atg-v4-random-cloze__output" data-atg-v4-random-cloze-output></div>'
        + '<noscript><div class="atg-v4-random-cloze__fallback">' + cloze + '</div></noscript>'
        + '</section>'
    )
    return "{{#" + field_name + "}}" + content + "{{/" + field_name + "}}"


def _field_name(source):
    if not isinstance(source, Mapping):
        raise ClozeRenderError("Cloze source must be a field reference.")
    name = source.get("field")
    if not isinstance(name, str) or not _FIELD_NAME_RE.fullmatch(name):
        raise ClozeRenderError("Cloze source has an invalid Anki field name.")
    return name


def _descriptor(field_content, field_name):
    if not isinstance(field_content, Mapping):
        raise ClozeRenderError("field_content must be an object.")
    descriptor = field_content.get(field_name)
    if not isinstance(descriptor, Mapping):
        raise ClozeRenderError("Cloze source must have a declared Shape.")
    return descriptor
