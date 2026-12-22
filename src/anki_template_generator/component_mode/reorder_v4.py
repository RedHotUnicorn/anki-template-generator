"""Static Anki-template markup for Component Mode v4 Reorder tasks."""
from collections.abc import Mapping
import html
import json
import re

_FIELD_NAME_RE = re.compile(r"^(?=.*\S)[^{}<>\x00-\x1f]+$")
_COMPONENT_ID_RE = re.compile(r"^[a-z][a-z0-9_-]*$")
_COLUMN_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_ALLOWED_TYPES = {"text", "boolean", "number"}


class ReorderRenderError(ValueError):
    """Raised when a v4 Reorder task cannot be rendered."""


def render_reorder_task(node, field_content):
    """Render a Front-side Reorder task and its required Anki field carrier."""
    config = _reorder_config(node, field_content)
    return _render_reorder_host(config, result=False)


def render_task_result_node(node, front_tasks, field_content):
    """Render a Back result for the matching Front-side Reorder task."""
    if not isinstance(node, Mapping) or node.get("kind") != "task_result":
        raise ReorderRenderError("Task result node must use kind 'task_result'.")
    task_id = node.get("for")
    if not isinstance(task_id, str) or not _COMPONENT_ID_RE.fullmatch(task_id):
        raise ReorderRenderError("Task result must reference a valid task ID.")
    task = _find_front_task(front_tasks, task_id)
    if task is None:
        raise ReorderRenderError(
            "Task result references unknown Front task {!r}.".format(task_id)
        )
    if task.get("id") != task_id or task.get("task") != "reorder":
        raise ReorderRenderError(
            "Task result {!r} does not reference the matching Reorder task.".format(
                task_id
            )
        )
    return _render_reorder_host(_reorder_config(task, field_content), result=True)


def _find_front_task(front_tasks, task_id):
    if isinstance(front_tasks, Mapping):
        candidate = front_tasks.get(task_id)
        if isinstance(candidate, Mapping):
            return candidate
        values = front_tasks.values()
    else:
        values = front_tasks if isinstance(front_tasks, (list, tuple)) else ()
    for candidate in values:
        if (
            isinstance(candidate, Mapping)
            and candidate.get("kind") == "task"
            and candidate.get("id") == task_id
        ):
            return candidate
    return None


def _reorder_config(node, field_content):
    if not isinstance(node, Mapping):
        raise ReorderRenderError("Reorder task must be an object.")
    if node.get("kind") != "task" or node.get("task") != "reorder":
        raise ReorderRenderError("Reorder renderer requires task 'reorder'.")
    task_id = node.get("id")
    if not isinstance(task_id, str) or not _COMPONENT_ID_RE.fullmatch(task_id):
        raise ReorderRenderError("Reorder task must have a valid ID.")
    if not isinstance(field_content, Mapping):
        raise ReorderRenderError("field_content must be an object.")
    reference = node.get("items")
    if not isinstance(reference, Mapping):
        raise ReorderRenderError("Reorder items must be a field reference.")
    field_name = reference.get("field")
    if not isinstance(field_name, str) or not _FIELD_NAME_RE.fullmatch(field_name):
        raise ReorderRenderError("Reorder items has an invalid field name.")
    descriptor = field_content.get(field_name)
    if not isinstance(descriptor, Mapping) or descriptor.get("shape") != "table":
        raise ReorderRenderError("Reorder items must reference a declared Table field.")
    raw_columns = descriptor.get("columns")
    if not isinstance(raw_columns, list) or not raw_columns:
        raise ReorderRenderError("Reorder Table must declare columns.")
    columns = []
    names = set()
    for column in raw_columns:
        if not isinstance(column, Mapping):
            raise ReorderRenderError("Reorder has an invalid Table column.")
        name = column.get("name")
        column_type = column.get("type", "text")
        if (
            not isinstance(name, str)
            or not _COLUMN_NAME_RE.fullmatch(name)
            or name in names
        ):
            raise ReorderRenderError(
                "Reorder columns must have unique identifier names."
            )
        if not isinstance(column_type, str) or column_type not in _ALLOWED_TYPES:
            raise ReorderRenderError(
                "Reorder column {!r} has an unsupported type.".format(name)
            )
        names.add(name)
        columns.append({"name": name, "type": column_type})
    column_types = {column["name"]: column["type"] for column in columns}
    if column_types.get("position") != "number":
        raise ReorderRenderError("Reorder Table requires a position:number column.")
    if column_types.get("value") != "text":
        raise ReorderRenderError("Reorder Table requires a value:text column.")
    row_separator = descriptor.get("row_separator", "\n|")
    column_separator = descriptor.get("column_separator", "~")
    if (
        not isinstance(row_separator, str)
        or not row_separator
        or not isinstance(column_separator, str)
        or not column_separator
    ):
        raise ReorderRenderError("Reorder Table separators must be non-empty strings.")
    if row_separator in column_separator or column_separator in row_separator:
        raise ReorderRenderError("Reorder Table separators must not overlap.")
    return {
        "id": task_id,
        "items": {
            "field": field_name,
            "columns": columns,
            "row_separator": row_separator,
            "column_separator": column_separator,
        },
    }


def _render_reorder_host(config, result):
    field_name = config["items"]["field"]
    config_attribute = _escape_config_attribute(config)
    root_attribute = (
        "data-atg-v4-reorder-result" if result else "data-atg-v4-reorder"
    )
    mount_attribute = (
        "data-atg-v4-reorder-result-mount"
        if result
        else "data-atg-v4-reorder-mount"
    )
    fallback_title = "Reorder result data" if result else "Reorder exercise data"
    fallback = (
        '<noscript><div class="atg-v4-reorder__noscript">'
        "<p>JavaScript is required for this interactive task.</p>"
        "<p>{}:</p><pre>{{{{{}}}}}</pre>".format(
            html.escape(fallback_title), field_name
        )
        + "</div></noscript>"
    )
    carrier = (
        '<template data-atg-v4-reorder-field="items">'
        + "{{" + field_name + "}}"
        + "</template>"
    )
    return (
        '<section class="atg-v4-reorder" {} data-atg-v4-reorder-config="{}">'.format(
            root_attribute, config_attribute
        )
        + carrier
        + '<div class="atg-v4-reorder__mount" {}>'.format(mount_attribute)
        + fallback
        + "</div></section>"
    )


def _escape_config_attribute(config):
    serialized = json.dumps(config, ensure_ascii=False, separators=(",", ":"))
    escaped = html.escape(serialized, quote=True)
    return escaped.replace("{{", "&#123;&#123;").replace("}}", "&#125;&#125;")
