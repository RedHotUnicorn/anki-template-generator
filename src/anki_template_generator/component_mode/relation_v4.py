"""Static Anki-template markup for Component Mode v4 Relation tasks.

The renderer only emits field carriers and mount points. The task state,
interaction, and Back-side evaluation live in the standalone v4 runtime.
"""

from collections.abc import Mapping
import html
import json
import re


_FIELD_NAME_RE = re.compile(r"^(?=.*\S)[^{}<>\x00-\x1f]+$")
_COMPONENT_ID_RE = re.compile(r"^[a-z][a-z0-9_-]*$")
_COLUMN_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_ALLOWED_TYPES = {"text", "boolean", "number"}
_ALLOWED_DIRECTIONS = {"source_to_target", "target_to_source"}


class RelationRenderError(ValueError):
    """Raised when a v4 Relation task cannot be rendered."""


def render_relation_task(node, field_content):
    """Render a Front-side Relation task and its required Anki field carriers."""
    config = _relation_config(node, field_content)
    return _render_relation_host(config, result=False)


def render_task_result_node(node, front_tasks, field_content):
    """Render a Back-side result for the Front Relation task named by its for ID.

    front_tasks may be a mapping from task ID to task node or an iterable of
    Front task nodes. The renderer resolves the original task instead of
    duplicating its field references in the Back configuration.
    """
    if not isinstance(node, Mapping) or node.get("kind") != "task_result":
        raise RelationRenderError("Task result node must use kind 'task_result'.")
    task_id = node.get("for")
    if not isinstance(task_id, str) or not _COMPONENT_ID_RE.fullmatch(task_id):
        raise RelationRenderError("Task result must reference a valid task ID.")

    task = _find_front_task(front_tasks, task_id)
    if task is None:
        raise RelationRenderError(
            "Task result references unknown Front task {!r}.".format(task_id)
        )
    if task.get("id") != task_id or task.get("task") != "relation":
        raise RelationRenderError(
            "Task result {!r} does not reference the matching Relation task.".format(task_id)
        )

    config = _relation_config(task, field_content)
    return _render_relation_host(config, result=True)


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


def _relation_config(node, field_content):
    if not isinstance(node, Mapping):
        raise RelationRenderError("Relation task must be an object.")
    if node.get("kind") != "task" or node.get("task") != "relation":
        raise RelationRenderError("Relation renderer requires task 'relation'.")

    task_id = node.get("id")
    if not isinstance(task_id, str) or not _COMPONENT_ID_RE.fullmatch(task_id):
        raise RelationRenderError("Relation task must have a valid ID.")

    direction = node.get("direction", "source_to_target")
    if not isinstance(direction, str) or direction not in _ALLOWED_DIRECTIONS:
        raise RelationRenderError("Relation direction is not supported.")

    if not isinstance(field_content, Mapping):
        raise RelationRenderError("field_content must be an object.")

    config = {
        "id": task_id,
        "direction": direction,
        "source_pool": _table_ref(
            node.get("source_pool"), field_content, "source_pool", "pool"
        ),
        "target_pool": _table_ref(
            node.get("target_pool"), field_content, "target_pool", "pool"
        ),
        "expected_relations": _table_ref(
            node.get("expected_relations"),
            field_content,
            "expected_relations",
            "relations",
        ),
        "distractors": {},
    }

    distractors = node.get("distractors", {})
    if not isinstance(distractors, Mapping):
        raise RelationRenderError("Relation distractors must be an object.")
    unsupported = set(distractors) - {"source", "target"}
    if unsupported:
        raise RelationRenderError("Relation contains unsupported distractor side(s).")
    for side in ("source", "target"):
        if side in distractors:
            config["distractors"][side] = _table_ref(
                distractors[side], field_content, "distractors." + side, "distractor"
            )
    return config


def _table_ref(reference, field_content, path, purpose):
    if not isinstance(reference, Mapping):
        raise RelationRenderError("Relation {} must be a field reference.".format(path))
    field_name = reference.get("field")
    if not isinstance(field_name, str) or not _FIELD_NAME_RE.fullmatch(field_name):
        raise RelationRenderError("Relation {} has an invalid field name.".format(path))

    descriptor = field_content.get(field_name)
    if not isinstance(descriptor, Mapping) or descriptor.get("shape") != "table":
        raise RelationRenderError(
            "Relation {} must reference a declared Table field.".format(path)
        )

    raw_columns = descriptor.get("columns")
    if not isinstance(raw_columns, list) or not raw_columns:
        raise RelationRenderError("Relation {} Table must declare columns.".format(path))

    columns = []
    names = set()
    for column in raw_columns:
        if not isinstance(column, Mapping):
            raise RelationRenderError("Relation {} has an invalid column.".format(path))
        name = column.get("name")
        column_type = column.get("type", "text")
        if (
            not isinstance(name, str)
            or not _COLUMN_NAME_RE.fullmatch(name)
            or name in names
        ):
            raise RelationRenderError(
                "Relation {} columns must have unique identifier names.".format(path)
            )
        if not isinstance(column_type, str) or column_type not in _ALLOWED_TYPES:
            raise RelationRenderError(
                "Relation {} column {!r} has an unsupported type.".format(path, name)
            )
        names.add(name)
        columns.append({"name": name, "type": column_type})

    if purpose == "pool":
        required = {"id": "text", "short": "text"}
        if any(
            next(
                (column["type"] for column in columns if column["name"] == name),
                None,
            )
            != column_type
            for name, column_type in required.items()
        ):
            raise RelationRenderError(
                "Relation {} requires id:text and short:text columns.".format(path)
            )
        rich_type = next(
            (column["type"] for column in columns if column["name"] == "rich"),
            None,
        )
        if rich_type not in (None, "text"):
            raise RelationRenderError(
                "Relation {} optional rich column must be text.".format(path)
            )
    elif purpose == "relations":
        column_types = {column["name"]: column["type"] for column in columns}
        if column_types != {"source_id": "text", "target_id": "text"}:
            raise RelationRenderError(
                "Relation expected_relations must have source_id:text and target_id:text."
            )
    elif purpose == "distractor":
        column_types = {column["name"]: column["type"] for column in columns}
        if column_types != {"id": "text"}:
            raise RelationRenderError(
                "Relation distractors must be a one-column id:text Table."
            )

    row_separator = descriptor.get("row_separator", "\n|")
    column_separator = descriptor.get("column_separator", "~")
    if (
        not isinstance(row_separator, str)
        or not row_separator
        or not isinstance(column_separator, str)
        or not column_separator
    ):
        raise RelationRenderError(
            "Relation {} Table separators must be non-empty strings.".format(path)
        )
    if row_separator in column_separator or column_separator in row_separator:
        raise RelationRenderError(
            "Relation {} Table separators must not overlap.".format(path)
        )

    return {
        "field": field_name,
        "columns": columns,
        "row_separator": row_separator,
        "column_separator": column_separator,
    }


def _render_relation_host(config, result):
    carriers = []
    for key in ("source_pool", "target_pool", "expected_relations"):
        reference = config[key]
        carriers.append(_render_carrier(key, reference["field"]))
    for side in ("source", "target"):
        reference = config["distractors"].get(side)
        if reference is not None:
            carriers.append(
                _render_carrier("distractors_" + side, reference["field"])
            )

    config_attribute = _escape_config_attribute(config)
    root_attribute = (
        "data-atg-v4-relation-result"
        if result
        else "data-atg-v4-relation"
    )
    mount_attribute = (
        "data-atg-v4-relation-result-mount"
        if result
        else "data-atg-v4-relation-mount"
    )

    fallback = _render_noscript(config, result)
    return (
        '<section class="atg-v4-relation" {} data-atg-v4-relation-config="{}">'.format(
            root_attribute, config_attribute
        )
        + "".join(carriers)
        + '<div class="atg-v4-relation__mount" {}>'.format(mount_attribute)
        + fallback
        + "</div></section>"
    )


def _render_carrier(key, field_name):
    return (
        '<template data-atg-v4-relation-field="{}">'.format(
            html.escape(key, quote=True)
        )
        + "{{" + field_name + "}}"
        + "</template>"
    )


def _render_noscript(config, result):
    title = "Relation result data" if result else "Relation exercise data"
    field_names = [
        config["source_pool"]["field"],
        config["target_pool"]["field"],
    ]
    if result:
        field_names.append(config["expected_relations"]["field"])
    fields = "".join("<pre>{{" + name + "}}</pre>" for name in field_names)
    return (
        "<noscript><div class=\"atg-v4-relation__noscript\">"
        "<p>JavaScript is required for this interactive task.</p>"
        "<p>" + html.escape(title) + ":</p>"
        + fields
        + "</div></noscript>"
    )


def _escape_config_attribute(config):
    serialized = json.dumps(config, ensure_ascii=False, separators=(",", ":"))
    escaped = html.escape(serialized, quote=True)
    return escaped.replace("{{", "&#123;&#123;").replace("}}", "&#125;&#125;")
