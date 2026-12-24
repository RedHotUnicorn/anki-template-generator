"""Static Anki-template markup for Component Mode v4 Answer tasks."""
from collections.abc import Mapping
import html
import json
import re

_FIELD_NAME_RE = re.compile(r"^(?=.*\S)[^{}<>\x00-\x1f]+$")
_COMPONENT_ID_RE = re.compile(r"^[a-z][a-z0-9_-]*$")


class AnswerRenderError(ValueError):
    """Raised when a v4 Answer task cannot be rendered."""


def render_answer_task(node, field_content):
    config = _answer_config(node, field_content)
    return _render_answer_host(config, result=False)


def render_task_result_node(node, front_tasks, field_content):
    if not isinstance(node, Mapping) or node.get("kind") != "task_result":
        raise AnswerRenderError("Task result node must use kind 'task_result'.")
    task_id = node.get("for")
    if not isinstance(task_id, str) or not _COMPONENT_ID_RE.fullmatch(task_id):
        raise AnswerRenderError("Task result must reference a valid task ID.")
    task = _find_front_task(front_tasks, task_id)
    if task is None or task.get("task") != "answer" or task.get("id") != task_id:
        raise AnswerRenderError("Task result does not reference the matching Answer task.")
    return _render_answer_host(_answer_config(task, field_content), result=True)


def _find_front_task(front_tasks, task_id):
    if isinstance(front_tasks, Mapping):
        candidate = front_tasks.get(task_id)
        if isinstance(candidate, Mapping):
            return candidate
        values = front_tasks.values()
    else:
        values = front_tasks if isinstance(front_tasks, (list, tuple)) else ()
    for candidate in values:
        if isinstance(candidate, Mapping) and candidate.get("kind") == "task" and candidate.get("id") == task_id:
            return candidate
    return None


def _answer_config(node, field_content):
    if not isinstance(node, Mapping) or node.get("kind") != "task" or node.get("task") != "answer":
        raise AnswerRenderError("Answer renderer requires task 'answer'.")
    task_id = node.get("id")
    if not isinstance(task_id, str) or not _COMPONENT_ID_RE.fullmatch(task_id):
        raise AnswerRenderError("Answer task must have a valid ID.")
    if not isinstance(field_content, Mapping):
        raise AnswerRenderError("field_content must be an object.")
    prompt = node.get("prompt")
    if prompt is not None and not isinstance(prompt, Mapping):
        raise AnswerRenderError("Answer prompt must be an object.")
    prompt_ref = prompt.get("source") if prompt else None
    prompt_field = _field_ref(prompt_ref, field_content, "prompt", "list", optional=True)
    evaluation = node.get("evaluation")
    if not isinstance(evaluation, Mapping) or evaluation.get("kind") != "regex":
        raise AnswerRenderError("Answer evaluation must use kind 'regex'.")
    pattern_field = _field_ref(evaluation.get("pattern_source"), field_content, "evaluation.pattern_source", "scalar")
    response = node.get("response")
    if not isinstance(response, Mapping) or response.get("kind") != "text":
        raise AnswerRenderError("Answer response must use kind 'text'.")
    response_config = {
        "kind": "text",
        "show_label": response.get("show_label", False),
    }
    if not isinstance(response_config["show_label"], bool):
        raise AnswerRenderError("Answer response.show_label must be a boolean.")
    for option in ("label", "placeholder"):
        value = response.get(option)
        if value is not None:
            if not isinstance(value, str) or not value.strip():
                raise AnswerRenderError(
                    "Answer response.{} must be non-empty text.".format(option)
                )
            response_config[option] = value
    if prompt and prompt.get("choose", "random_one") != "random_one":
        raise AnswerRenderError("Answer prompt supports only choose 'random_one'.")
    return {
        "id": task_id,
        "prompt": prompt_field,
        "pattern": pattern_field,
        "response": response_config,
    }


def _field_ref(reference, field_content, path, shape, optional=False):
    if reference is None and optional:
        return None
    if not isinstance(reference, Mapping):
        raise AnswerRenderError("Answer {} must be a field reference.".format(path))
    name = reference.get("field")
    if not isinstance(name, str) or not _FIELD_NAME_RE.fullmatch(name):
        raise AnswerRenderError("Answer {} has an invalid field name.".format(path))
    descriptor = field_content.get(name)
    if not isinstance(descriptor, Mapping) or descriptor.get("shape") != shape:
        raise AnswerRenderError("Answer {} must reference a declared {} field.".format(path, shape.title()))
    if shape == "list":
        separator = descriptor.get("separator", "|")
        if not isinstance(separator, str) or not separator:
            raise AnswerRenderError("Answer prompt List separator must be non-empty.")
        return {"field": name, "separator": separator}
    return {"field": name}


def _carrier(name, field):
    if name == "pattern":
        return '<span data-atg-v4-answer-pattern hidden>{{text:' + field + '}}</span>'
    return '<template data-atg-v4-answer-field="{}">{{{{{}}}}}</template>'.format(html.escape(name, quote=True), field)


def _render_answer_host(config, result):
    carriers = []
    if config["prompt"]:
        carriers.append(_carrier("prompt", config["prompt"]["field"]))
    carriers.append(_carrier("pattern", config["pattern"]["field"]))
    config_attribute = html.escape(json.dumps(config, ensure_ascii=False, separators=(",", ":")), quote=True)
    root_attr = "data-atg-v4-answer-result" if result else "data-atg-v4-answer"
    mount_attr = "data-atg-v4-answer-result-mount" if result else "data-atg-v4-answer-mount"
    fields = ([config["prompt"]["field"]] if config["prompt"] else []) + [config["pattern"]["field"]]
    fallback = '<noscript><div class="atg-v4-answer__noscript"><p>JavaScript is required for this interactive task.</p>' + "".join("<p>{{" + html.escape(field) + "}}</p>" for field in fields) + "</div></noscript>"
    card_id = '<span data-atg-v4-answer-card-id hidden>{{CardID}}</span>'
    return '<section class="atg-v4-answer" {} data-atg-v4-answer-config="{}">'.format(root_attr, config_attribute) + "".join(carriers) + card_id + '<div class="atg-v4-answer__mount" {}>'.format(mount_attr) + fallback + "</div></section>"
