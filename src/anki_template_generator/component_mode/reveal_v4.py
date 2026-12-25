"""Static Anki-template markup for Component Mode v4 Reveal tasks."""
from collections.abc import Mapping
import html
import json
import re


_FIELD_NAME_RE = re.compile(r"^(?=.*\S)[^{}<>\x00-\x1f]+$")
_COMPONENT_ID_RE = re.compile(r"^[a-z][a-z0-9_-]*$")


class RevealRenderError(ValueError):
    """Raised when a v4 Reveal task cannot be rendered."""


def render_reveal_task(node, field_content):
    """Render a Front-side Reveal task and its required Anki List carrier."""
    config = _reveal_config(node, field_content)
    return _render_reveal_host(config)


def _reveal_config(node, field_content):
    if not isinstance(node, Mapping) or node.get("kind") != "task" or node.get("task") != "reveal":
        raise RevealRenderError("Reveal renderer requires task 'reveal'.")

    task_id = node.get("id")
    if not isinstance(task_id, str) or not _COMPONENT_ID_RE.fullmatch(task_id):
        raise RevealRenderError("Reveal task must have a valid ID.")
    if not isinstance(field_content, Mapping):
        raise RevealRenderError("field_content must be an object.")

    reference = node.get("source")
    if not isinstance(reference, Mapping):
        raise RevealRenderError("Reveal source must be a field reference.")
    field_name = reference.get("field")
    if not isinstance(field_name, str) or not _FIELD_NAME_RE.fullmatch(field_name):
        raise RevealRenderError("Reveal source has an invalid field name.")

    descriptor = field_content.get(field_name)
    if not isinstance(descriptor, Mapping) or descriptor.get("shape") != "list":
        raise RevealRenderError("Reveal source must reference a declared List field.")
    separator = descriptor.get("separator", "|")
    if not isinstance(separator, str) or not separator:
        raise RevealRenderError("Reveal List separator must be non-empty.")

    placeholder = node.get("placeholder", "?")
    if not isinstance(placeholder, str):
        raise RevealRenderError("Reveal placeholder must be text.")

    behavior = node.get("behavior", "stop")
    if not isinstance(behavior, str) or behavior not in {"stop", "cycle"}:
        raise RevealRenderError("Reveal behavior must be 'stop' or 'cycle'.")

    order = node.get("order", "original")
    if not isinstance(order, str) or order not in {"original", "random"}:
        raise RevealRenderError("Reveal order must be 'original' or 'random'.")

    return {
        "id": task_id,
        "source": {"field": field_name, "separator": separator},
        "placeholder": placeholder,
        "behavior": behavior,
        "order": order,
        "action_scope": "reveal." + task_id,
    }


def _render_reveal_host(config):
    field_name = config["source"]["field"]
    serialized = json.dumps(config, ensure_ascii=False, separators=(",", ":"))
    config_attribute = html.escape(serialized, quote=True)
    config_attribute = config_attribute.replace("{{", "&#123;&#123;").replace("}}", "&#125;&#125;")
    scope = html.escape(config["action_scope"], quote=True)
    placeholder = html.escape(config["placeholder"])
    carrier = (
        '<template data-atg-v4-reveal-source>'
        + "{{" + field_name + "}}"
        + "</template>"
    )
    controls = (
        '<span class="atg-v4-reveal__label">Hint</span>'
        '<div class="atg-v4-reveal__controls">'
        '<button type="button" class="atg-v4-reveal__previous" '
        'data-atg-v4-reveal-previous hidden disabled aria-label="Previous hint">'
        '<span class="atg-v4-reveal__glyph" aria-hidden="true">‹</span></button>'
        '<div class="atg-v4-reveal__body">'
        '<span class="atg-v4-reveal__value" data-atg-v4-reveal-value '
        'role="status" aria-live="polite">' + placeholder + '</span>'
        '<span class="atg-v4-reveal__counter" '
        'data-atg-v4-reveal-counter>0 / 0</span></div>'
        '<button type="button" class="atg-v4-reveal__button" '
        'data-atg-v4-reveal-next hidden aria-label="Reveal next hint">'
        '<span class="atg-v4-reveal__glyph" aria-hidden="true">›</span></button>'
        '</div>'
    )
    fallback = (
        '<noscript><div class="atg-v4-reveal__noscript">'
        "<p>JavaScript is required for progressive reveal. Original List values:</p>"
        "<div>{{" + field_name + "}}</div>"
        "</div></noscript>"
    )
    return (
        '<section class="anki-component atg-v4-reveal" data-atg-v4-reveal '
        'data-atg-v4-reveal-config="{}" data-anki-action-scope="{}">'.format(
            config_attribute, scope
        )
        + carrier
        + controls
        + fallback
        + "</section>"
    )
