"""Dependency-aware runtime assembly for Component Mode v4."""

from collections.abc import Mapping
from importlib.resources import files
import json
import re

from anki_template_generator.rendering.source_config import render_html_comment


_PACKAGE = "anki_template_generator"
_ASSET_ROOT = ("assets", "runtime")


def component_v4_features(config):
    """Return the v4 theme features present in the Front/Back composition."""
    features = set()
    for side in ("front", "back"):
        for node in config.get(side, []):
            if not isinstance(node, Mapping):
                continue
            kind = node.get("kind")
            if kind == "content":
                features.add("content")
                if node.get("render", "anki_html") == "anki_cloze":
                    features.add("randomized_cloze")
            elif kind == "anki_cloze":
                features.add("anki_cloze")
            elif kind == "task" and isinstance(node.get("task"), str):
                features.add(node["task"])
    return frozenset(features)


def _requires_list_or_table_content(config):
    field_content = config.get("field_content", {})
    if not isinstance(field_content, Mapping):
        return False
    for side in ("front", "back"):
        for node in config.get(side, []):
            if not isinstance(node, Mapping) or node.get("kind") != "content":
                continue
            if node.get("render", "anki_html") != "anki_html":
                continue
            source = node.get("source")
            if not isinstance(source, Mapping):
                continue
            descriptor = field_content.get(source.get("field"))
            if isinstance(descriptor, Mapping) and descriptor.get("shape") in {"list", "table"}:
                return True
    return False


def build_component_v4_javascript(config, user_javascript=None):
    """Build one deduplicated v4 runtime with shared dependencies emitted first."""
    features = component_v4_features(config)
    task_features = {"relation", "reorder", "answer", "reveal", "randomized_cloze"}
    has_task_runtime = bool(features.intersection(task_features))
    needs_content_runtime = _requires_list_or_table_content(config) or has_task_runtime
    local_config = config.get("local_config")
    needs_card_config = isinstance(local_config, Mapping) and needs_content_runtime
    interaction = config.get("interaction")
    user_source = user_javascript if isinstance(user_javascript, str) else ""
    if not (needs_content_runtime or interaction is not None or user_source.strip()):
        return None

    assets = ["bootstrap.js", "interactions.js"]
    if needs_card_config:
        assets.append("card_config_v4.js")
    if needs_content_runtime:
        assets.append("table_tokenizer.js")
    if features.intersection({"relation", "reorder", "answer", "randomized_cloze"}):
        assets.append("attempt_persistence.js")
    if needs_content_runtime:
        assets.append("content_v4.js")

    task_modules = {
        "randomized_cloze": "randomized_cloze_v4.js",
        "answer": "answer_v4.js",
        "reveal": "reveal_v4.js",
        "relation": "relation_v4.js",
        "reorder": "reorder_v4.js",
    }
    for feature in ("randomized_cloze", "answer", "reveal", "relation", "reorder"):
        if feature in features:
            assets.append(task_modules[feature])

    package = files(_PACKAGE)
    sources = []
    for filename in assets:
        source = package.joinpath(*_ASSET_ROOT, filename).read_bytes().decode("utf-8")
        sources.append("// ATG V4 RUNTIME: " + filename + "\n" + source)
        if filename == "card_config_v4.js":
            sources.append(
                "// ATG V4 INITIALIZATION: resolve bounded per-note parser overrides\n"
                "window.AnkiTemplateV4CardConfig.apply(document);\n"
            )

    if "relation" in features:
        sources.append(
            "// ATG V4 INITIALIZATION: Relation Front and Back\n"
            "window.AnkiTemplateV4Relation.initializeFront(document);\n"
            "window.AnkiTemplateV4Relation.initializeBack(document);\n"
        )

    if user_source.strip():
        safe_source = re.sub(r"</script", r"<\\/script", user_source, flags=re.IGNORECASE)
        sources.append(
            "// ATG V4 USER JAVASCRIPT\n"
            + "(function () {\n" + safe_source + "\n}).call(window);\n"
        )

    if interaction is not None:
        serialized = json.dumps(interaction, ensure_ascii=True, separators=(",", ":"))
        serialized = (
            serialized.replace("&", "\\u0026")
            .replace("<", "\\u003c")
            .replace(">", "\\u003e")
        )
        sources.append(
            "// ATG V4 INTERACTION CONFIGURATION\n"
            "window.AnkiTemplate.configureInteractions(" + serialized + ");\n"
        )

    return "\n".join(sources)


def inline_component_v4_javascript(template, javascript):
    """Append one guarded runtime script to an Anki Front or Back template."""
    if not javascript:
        return template
    script_comment = render_html_comment(
        "V4 JAVASCRIPT RUNTIME",
        [
            "Component Mode v4 shared APIs and configured task runtimes.",
            "Shared dependencies are emitted once and before dependent modules.",
        ],
    )
    script = (
        script_comment
        + "\n<script>\n"
        + "(function (script) {\n"
        + '  if (!script || script.getAttribute("data-atg-initialized") === "true") return;\n'
        + '  script.setAttribute("data-atg-initialized", "true");\n'
        + javascript
        + "\n})(document.currentScript);\n"
        + "</script>\n"
    )
    body_matches = list(re.finditer(r"</body\s*>", template, flags=re.IGNORECASE))
    html_matches = list(re.finditer(r"</html\s*>", template, flags=re.IGNORECASE))
    insertion = body_matches[-1] if body_matches else html_matches[-1] if html_matches else None
    if insertion:
        return template[:insertion.start()] + script + template[insertion.start():]
    return template + ("\n" if template and not template.endswith("\n") else "") + script
