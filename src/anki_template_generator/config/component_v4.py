"""Cross-reference and consumer validation for Component Mode v4.

This module complements the JSON Schema. It deliberately uses only the standard
library and does not participate in the existing v3 configuration path.
"""

import re
from pathlib import PurePosixPath, PureWindowsPath
from collections.abc import Mapping


_FIELD_NAME_RE = re.compile(r"^(?=.*\S)[^{}<>\x00-\x1f]+$")
_COLUMN_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_COMPONENT_ID_RE = re.compile(r"^[a-z][a-z0-9_-]*$")
_ALLOWED_COLUMN_TYPES = {"text", "boolean", "number"}


def validate_component_v4_semantics(config):
    """Raise ValueError when a structurally valid v4 config is semantically invalid.

    Run this after validating the document against the v4 JSON Schema. This
    function checks configuration-time facts only; it cannot inspect values
    stored in Anki notes, which are validated later by the Shape parser.
    """
    validator = _ComponentV4SemanticValidator(config)
    validator.validate()


class _ComponentV4SemanticValidator:
    def __init__(self, config):
        self.config = config
        self.errors = []
        self.field_content = {}
        self.column_maps = {}
        self.referenced_fields = set()
        self.front_tasks = {}
        self.back_results = []
        self.randomized_content = {}

    def error(self, path, message):
        self.errors.append("{}: {}".format(path, message))

    def validate(self):
        if not isinstance(self.config, Mapping):
            raise ValueError("Component Mode v4 config must be a JSON object")

        self._validate_root()
        self._validate_structure()
        self._validate_field_content()
        self._validate_sides()
        self._validate_header()
        self._validate_interaction()
        self._validate_references()
        self._validate_task_results()
        self._validate_randomized_content()
        self._validate_local_config()
        self._validate_javascript()

        if self.errors:
            raise ValueError(
                "Invalid Component Mode v4 configuration:\n- "
                + "\n- ".join(self.errors)
            )

    def _check_properties(self, value, allowed, path, required=()):
        if not isinstance(value, Mapping):
            return
        for key in value:
            if key not in allowed:
                self.error(path + "." + str(key), "is not a supported property")
        for key in required:
            if key not in value:
                self.error(path + "." + key, "is required")

    def _validate_structure(self):
        self._check_properties(
            self.config,
            {
                "schema_version", "mode", "name", "field_content", "front", "back",
                "header", "interaction", "javascript", "local_config",
            },
            "root",
            required={"schema_version", "name", "front", "back"},
        )
        if "mode" in self.config and self.config.get("mode") != "component":
            self.error("mode", "must be 'component' when present")

        local_config = self.config.get("local_config")
        if local_config is not None:
            self._check_properties(
                local_config, {"field"}, "local_config", required={"field"}
            )

    def _validate_node_structure(self, node, path):
        kind = node.get("kind")
        if kind == "content":
            self._check_properties(
                node,
                {"kind", "id", "source", "role", "label", "render", "presentation"},
                path,
                required={"kind", "source", "role"},
            )
            presentation = node.get("presentation")
            if isinstance(presentation, Mapping):
                self._check_properties(
                    presentation,
                    {
                        "mode", "limit", "initial_visible", "display_limit", "order",
                        "show_columns", "select", "restore_on",
                    },
                    path + ".presentation",
                )
                order = presentation.get("order")
                if isinstance(order, Mapping):
                    self._check_properties(
                        order, {"by", "direction"}, path + ".presentation.order",
                        required={"by"},
                    )
        elif kind == "anki_cloze":
            self._check_properties(
                node, {"kind", "source"}, path, required={"kind", "source"}
            )
        elif kind == "task_result":
            self._check_properties(
                node, {"kind", "for"}, path, required={"kind", "for"}
            )
        elif kind == "task":
            task_type = node.get("task")
            definitions = {
                "relation": (
                    {"kind", "task", "id", "source_pool", "target_pool",
                     "expected_relations", "distractors", "direction"},
                    {"kind", "task", "id", "source_pool", "target_pool",
                     "expected_relations"},
                ),
                "reorder": (
                    {"kind", "task", "id", "items"},
                    {"kind", "task", "id", "items"},
                ),
                "answer": (
                    {"kind", "task", "id", "prompt", "response", "evaluation"},
                    {"kind", "task", "id", "response", "evaluation"},
                ),
                "reveal": (
                    {"kind", "task", "id", "source", "placeholder", "behavior", "order"},
                    {"kind", "task", "id", "source"},
                ),
            }
            definition = definitions.get(task_type)
            if definition:
                self._check_properties(node, definition[0], path, required=definition[1])
            if task_type == "relation":
                distractors = node.get("distractors")
                if isinstance(distractors, Mapping):
                    self._check_properties(
                        distractors, {"source", "target"}, path + ".distractors"
                    )
            elif task_type == "answer":
                prompt = node.get("prompt")
                if isinstance(prompt, Mapping):
                    self._check_properties(
                        prompt, {"source", "choose"}, path + ".prompt",
                        required={"source"},
                    )
                response = node.get("response")
                if isinstance(response, Mapping):
                    self._check_properties(
                        response,
                        {"kind", "placeholder", "label", "show_label"},
                        path + ".response",
                        required={"kind"},
                    )
                    for option in ("placeholder", "label"):
                        value = response.get(option)
                        if option in response and (
                            not isinstance(value, str) or not value.strip()
                        ):
                            self.error(
                                path + ".response." + option,
                                "must be non-empty text",
                            )
                    if "show_label" in response and not isinstance(
                        response["show_label"], bool
                    ):
                        self.error(
                            path + ".response.show_label",
                            "must be a boolean",
                        )
                evaluation = node.get("evaluation")
                if isinstance(evaluation, Mapping):
                    self._check_properties(
                        evaluation, {"kind", "pattern_source"},
                        path + ".evaluation", required={"kind", "pattern_source"},
                    )

    def _validate_root(self):
        if self.config.get("schema_version") != 4 or type(
            self.config.get("schema_version")
        ) is not int:
            self.error("schema_version", "must be exactly 4")

        name = self.config.get("name")
        if (
            not isinstance(name, str)
            or not name.strip()
            or name in {".", ".."}
            or any(char in name for char in ("/", "\\"))
            or any(ord(char) < 32 for char in name)
        ):
            self.error("name", "must be a safe single output-directory name")

        self.field_content = self.config.get("field_content", {})
        if not isinstance(self.field_content, Mapping):
            self.error("field_content", "must be an object")
            self.field_content = {}

        for side in ("front", "back"):
            if not isinstance(self.config.get(side), list):
                self.error(side, "must be an array")

    def _validate_field_content(self):
        for field_name, descriptor in self.field_content.items():
            path = "field_content.{}".format(field_name)
            if not self._valid_field_name(field_name):
                self.error(path, "contains an invalid Anki field name")
            if not isinstance(descriptor, Mapping):
                self.error(path, "must be an object")
                continue

            shape = descriptor.get("shape")
            if shape == "scalar":
                self._check_properties(descriptor, {"shape"}, path)
                continue
            if shape == "list":
                self._check_properties(descriptor, {"shape", "separator"}, path)
                separator = descriptor.get("separator", "|")
                if not isinstance(separator, str) or not separator:
                    self.error(path + ".separator", "must be a non-empty string")
                continue
            if shape != "table":
                self.error(path + ".shape", "must be scalar, list, or table")
                continue

            self._check_properties(
                descriptor,
                {"shape", "columns", "row_separator", "column_separator"},
                path,
                required={"shape", "columns"},
            )
            row_separator = descriptor.get("row_separator", "\n|")
            column_separator = descriptor.get("column_separator", "~")
            if not isinstance(row_separator, str) or not row_separator:
                self.error(
                    path + ".row_separator", "must be a non-empty string"
                )
            if not isinstance(column_separator, str) or not column_separator:
                self.error(
                    path + ".column_separator", "must be a non-empty string"
                )
            if (
                isinstance(row_separator, str)
                and row_separator
                and isinstance(column_separator, str)
                and column_separator
                and (
                    row_separator in column_separator
                    or column_separator in row_separator
                )
            ):
                self.error(
                    path,
                    "row_separator and column_separator must not contain one another",
                )

            columns = descriptor.get("columns")
            if not isinstance(columns, list) or not columns:
                self.error(path + ".columns", "must contain at least one column")
                self.column_maps[field_name] = {}
                continue

            column_map = {}
            for index, column in enumerate(columns):
                column_path = "{}.columns[{}]".format(path, index)
                if not isinstance(column, Mapping):
                    self.error(column_path, "must be an object")
                    continue
                self._check_properties(
                    column, {"name", "type"}, column_path, required={"name"}
                )
                name = column.get("name")
                if not isinstance(name, str) or not _COLUMN_NAME_RE.fullmatch(name):
                    self.error(
                        column_path + ".name",
                        "must be a simple column identifier",
                    )
                    continue
                if name in column_map:
                    self.error(path + ".columns", "duplicate column name {!r}".format(name))
                    continue
                column_type = column.get("type", "text")
                if column_type not in _ALLOWED_COLUMN_TYPES:
                    self.error(
                        column_path + ".type",
                        "must be text, boolean, or number",
                    )
                    continue
                column_map[name] = column_type
            self.column_maps[field_name] = column_map

    def _validate_sides(self):
        for side in ("front", "back"):
            nodes = self.config.get(side)
            if not isinstance(nodes, list):
                continue
            for index, node in enumerate(nodes):
                path = "{}[{}]".format(side, index)
                if not isinstance(node, Mapping):
                    self.error(path, "must be an object")
                    continue
                kind = node.get("kind")
                self._validate_node_structure(node, path)
                if kind == "content":
                    self._validate_content_node(node, side, path)
                elif kind == "anki_cloze":
                    field = self._read_ref(node.get("source"), path + ".source")
                    self._require_shape(field, "scalar", path + ".source")
                elif kind == "task":
                    self._validate_task_node(node, side, path)
                elif kind == "task_result":
                    if side != "back":
                        self.error(path, "task_result is only valid on Back")
                    target = node.get("for")
                    if isinstance(target, str):
                        self.back_results.append((target, path))
                    else:
                        self.error(path + ".for", "must reference a task ID")
                else:
                    self.error(path + ".kind", "is not a supported v4 node kind")

    def _validate_content_node(self, node, side, path):
        field = self._read_ref(node.get("source"), path + ".source")
        shape = self._shape(field)
        render = node.get("render", "anki_html")
        presentation = node.get("presentation")
        if render == "anki_cloze":
            self._require_shape(field, "list", path + ".source")
        if presentation is None:
            return
        if not isinstance(presentation, Mapping):
            self.error(path + ".presentation", "must be an object")
            return

        list_options = {
            "mode", "limit", "initial_visible", "display_limit", "select"
        }
        if list_options.intersection(presentation) and shape != "list":
            self.error(
                path + ".presentation",
                "list presentation options require a List source",
            )

        mode = presentation.get("mode", "expand")
        if "limit" in presentation and mode != "limit":
            self.error(
                path + ".presentation.limit",
                "is only valid with mode 'limit'",
            )
        if mode == "limit" and "limit" not in presentation:
            self.error(
                path + ".presentation.limit",
                "is required when mode is 'limit'",
            )
        for option in ("initial_visible", "display_limit"):
            if option in presentation and mode != "expand":
                self.error(
                    path + ".presentation." + option,
                    "is only valid with mode 'expand'",
                )

        show_columns = presentation.get("show_columns")
        if show_columns is not None:
            if shape != "table":
                self.error(
                    path + ".presentation.show_columns",
                    "requires a Table source",
                )
            elif isinstance(show_columns, list):
                available = self.column_maps.get(field, {})
                for column in show_columns:
                    if column not in available:
                        self.error(
                            path + ".presentation.show_columns",
                            "references unknown column {!r}".format(column),
                        )

        order = presentation.get("order")
        if isinstance(order, Mapping):
            if shape != "table":
                self.error(
                    path + ".presentation.order",
                    "column sorting requires a Table source",
                )
            else:
                column_name = order.get("by")
                if column_name not in self.column_maps.get(field, {}):
                    self.error(
                        path + ".presentation.order.by",
                        "references unknown Table column {!r}".format(column_name),
                    )

        selection = presentation.get("select")
        if selection in {"random_one", "restore"}:
            component_id = node.get("id")
            if not self._valid_component_id(component_id):
                self.error(path + ".id", "is required and must be a valid component ID")
            else:
                self.randomized_content.setdefault(component_id, []).append(
                    (side, selection, field, render, path)
                )
            expected_side = "front" if selection == "random_one" else "back"
            if side != expected_side:
                self.error(
                    path + ".presentation.select",
                    "'{}' is only valid on {}".format(selection, expected_side.title()),
                )

    def _validate_task_node(self, node, side, path):
        if side != "front":
            self.error(path, "tasks are only valid on Front")

        task_type = node.get("task")
        task_id = node.get("id")
        if not self._valid_component_id(task_id):
            self.error(path + ".id", "must be a valid component ID")
        elif side == "front":
            if task_id in self.front_tasks:
                self.error(path + ".id", "duplicates another Front task ID")
            else:
                self.front_tasks[task_id] = (task_type, path)

        if task_type == "relation":
            source = self._read_ref(node.get("source_pool"), path + ".source_pool")
            target = self._read_ref(node.get("target_pool"), path + ".target_pool")
            pairs = self._read_ref(
                node.get("expected_relations"),
                path + ".expected_relations",
            )
            self._validate_relation_pool(source, path + ".source_pool")
            self._validate_relation_pool(target, path + ".target_pool")
            self._validate_relation_pairs(pairs, path + ".expected_relations")

            distractors = node.get("distractors", {})
            if isinstance(distractors, Mapping):
                for side_name in ("source", "target"):
                    if side_name in distractors:
                        field = self._read_ref(
                            distractors[side_name],
                            path + ".distractors." + side_name,
                        )
                        self._validate_distractor_pool(
                            field,
                            path + ".distractors." + side_name,
                        )
        elif task_type == "reorder":
            field = self._read_ref(node.get("items"), path + ".items")
            self._require_shape(field, "table", path + ".items")
            columns = self.column_maps.get(field, {})
            self._require_column_type(
                columns, "position", "number", path + ".items"
            )
            self._require_column_type(columns, "value", "text", path + ".items")
        elif task_type == "answer":
            prompt = node.get("prompt")
            if isinstance(prompt, Mapping) and "source" in prompt:
                field = self._read_ref(
                    prompt.get("source"),
                    path + ".prompt.source",
                )
                self._require_shape(field, "list", path + ".prompt.source")
            evaluation = node.get("evaluation")
            if isinstance(evaluation, Mapping):
                field = self._read_ref(
                    evaluation.get("pattern_source"),
                    path + ".evaluation.pattern_source",
                )
                self._require_shape(
                    field, "scalar", path + ".evaluation.pattern_source"
                )
        elif task_type == "reveal":
            field = self._read_ref(node.get("source"), path + ".source")
            self._require_shape(field, "list", path + ".source")
        else:
            self.error(path + ".task", "is not a supported v4 task")

    def _validate_relation_pool(self, field, path):
        self._require_shape(field, "table", path)
        columns = self.column_maps.get(field, {})
        self._require_column_type(columns, "id", "text", path)
        self._require_column_type(columns, "short", "text", path)
        if "rich" in columns and columns["rich"] != "text":
            self.error(path, "optional 'rich' column must have type text")

    def _validate_relation_pairs(self, field, path):
        self._require_shape(field, "table", path)
        columns = self.column_maps.get(field, {})
        required = {"source_id": "text", "target_id": "text"}
        if columns and columns != required:
            self.error(
                path,
                "must have exactly source_id:text and target_id:text columns",
            )

    def _validate_distractor_pool(self, field, path):
        self._require_shape(field, "table", path)
        columns = self.column_maps.get(field, {})
        if columns and columns != {"id": "text"}:
            self.error(path, "must be a one-column table with id:text")

    def _require_column_type(self, columns, name, expected_type, path):
        actual = columns.get(name)
        if actual != expected_type:
            self.error(
                path,
                "requires column {}:{} (found {!r})".format(
                    name, expected_type, actual
                ),
            )

    def _validate_header(self):
        header = self.config.get("header")
        if header is None:
            return
        if not isinstance(header, Mapping):
            self.error("header", "must be an object")
            return
        self._check_properties(header, {"enabled", "show_on", "items"}, "header")
        if "enabled" in header and not isinstance(header["enabled"], bool):
            self.error("header.enabled", "must be a boolean")
        show_on = header.get("show_on", ["front", "back"])
        if not isinstance(show_on, list):
            self.error("header.show_on", "must be an array")
        elif any(not isinstance(side, str) for side in show_on) or len(show_on) != len(set(show_on)):
            self.error("header.show_on", "must contain unique side names")
        elif any(side not in {"front", "back"} for side in show_on):
            self.error("header.show_on", "values must be front or back")
        items = header.get("items", [])
        if not isinstance(items, list):
            self.error("header.items", "must be an array")
            return
        for index, item in enumerate(items):
            path = "header.items[{}]".format(index)
            if not isinstance(item, Mapping):
                self.error(path, "must be an object")
                continue
            item_kind = item.get("kind")
            if item_kind == "field":
                self._check_properties(
                    item, {"kind", "field", "position", "style"}, path,
                    required={"kind", "field"},
                )
                field_name = item.get("field")
                self._read_ref({"field": field_name}, path + ".field")
            elif item_kind == "text":
                self._check_properties(
                    item, {"kind", "text", "position", "style"}, path,
                    required={"kind", "text"},
                )
                if not isinstance(item.get("text"), str) or not item.get("text"):
                    self.error(path + ".text", "must be non-empty text")
            else:
                self.error(path + ".kind", "must be 'text' or 'field'")
            position = item.get("position", "left")
            if not isinstance(position, str) or position not in {"left", "center", "right"}:
                self.error(path + ".position", "must be left, center, or right")
            style = item.get("style")
            if style is not None and (
                not isinstance(style, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", style)
            ):
                self.error(path + ".style", "must be a simple CSS class token")

    def _read_ref(self, ref, path):
        if not isinstance(ref, Mapping):
            self.error(path, "must be a field reference object")
            return None
        self._check_properties(ref, {"field"}, path, required={"field"})
        field_name = ref.get("field")
        if not self._valid_field_name(field_name):
            self.error(path + ".field", "must be a valid Anki field name")
            return None
        self.referenced_fields.add(field_name)
        if field_name not in self.field_content:
            self.error(
                path,
                "references {!r}, which has no field_content Shape declaration".format(
                    field_name
                ),
            )
        return field_name

    def _shape(self, field):
        descriptor = self.field_content.get(field)
        if isinstance(descriptor, Mapping):
            return descriptor.get("shape")
        return None

    def _require_shape(self, field, expected, path):
        if field is None:
            return
        actual = self._shape(field)
        if actual is not None and actual != expected:
            self.error(
                path,
                "requires a {} field, but {!r} is declared as {}".format(
                    expected, field, actual
                ),
            )

    def _validate_interaction(self):
        interaction = self.config.get("interaction")
        if interaction is None:
            return
        if not isinstance(interaction, Mapping):
            self.error("interaction", "must be an object")
            return
        self._check_properties(
            interaction, {"keyboard", "user_actions", "debug"}, "interaction"
        )
        if "debug" in interaction and not isinstance(interaction["debug"], bool):
            self.error("interaction.debug", "must be a boolean")

        keyboard = interaction.get("keyboard", [])
        if not isinstance(keyboard, list):
            self.error("interaction.keyboard", "must be an array")
        else:
            binding_properties = {
                "key", "action", "ctrl", "alt", "shift", "prevent_default"
            }
            for index, binding in enumerate(keyboard):
                path = "interaction.keyboard[{}]".format(index)
                if not isinstance(binding, Mapping):
                    self.error(path, "must be an object")
                    continue
                self._check_properties(
                    binding, binding_properties, path, required={"key", "action"}
                )
                key = binding.get("key")
                action = binding.get("action")
                if not isinstance(key, str) or not key or len(key) > 30:
                    self.error(path + ".key", "must be text between 1 and 30 characters")
                if not isinstance(action, str) or not action:
                    self.error(path + ".action", "must be non-empty text")
                else:
                    self._validate_interaction_action(action, path + ".action")
                for flag in ("ctrl", "alt", "shift", "prevent_default"):
                    if flag in binding and not isinstance(binding[flag], bool):
                        self.error(path + "." + flag, "must be a boolean")

        user_actions = interaction.get("user_actions", {})
        if not isinstance(user_actions, Mapping):
            self.error("interaction.user_actions", "must be an object")
        else:
            for slot, action in user_actions.items():
                path = "interaction.user_actions." + str(slot)
                if slot not in {"1", "2", "3", "4", "5", "6", "7", "8"}:
                    self.error(path, "slot must be a string from '1' through '8'")
                if not isinstance(action, str) or not action:
                    self.error(path, "action must be non-empty text")
                else:
                    self._validate_interaction_action(action, path)

    def _validate_interaction_action(self, action, path):
        """Validate a configured action against the v4 runtime contract."""
        if action.strip() != action:
            self.error(path, "action must not contain surrounding whitespace")
            return

        global_actions = {
            "audio.replay",
            "diagnostics.toggle",
            "card.scroll_up",
            "card.scroll_down",
            "card.section_previous",
            "card.section_next",
            "list.active.previous",
            "list.active.next",
        }
        relation_actions = {
            "relation.option_previous",
            "relation.option_next",
            "relation.question_previous",
            "relation.question_next",
            "relation.answer_toggle",
            "relation.overview_toggle",
        }
        reorder_actions = {
            "reorder.item_focus_previous",
            "reorder.item_focus_next",
            "reorder.item_move_up",
            "reorder.item_move_down",
        }

        if action in global_actions:
            return

        if action in relation_actions:
            if not any(task_type == "relation" for task_type, _ in self.front_tasks.values()):
                self.error(path, "requires a Relation task on Front")
            return

        if action in reorder_actions:
            if not any(task_type == "reorder" for task_type, _ in self.front_tasks.values()):
                self.error(path, "requires a Reorder task on Front")
            return

        reveal_match = re.fullmatch(
            r"reveal\.([a-z][a-z0-9_-]*)\.(?:previous|next)", action
        )
        if reveal_match:
            task = self.front_tasks.get(reveal_match.group(1))
            if task is None or task[0] != "reveal":
                self.error(path, "references a Reveal task that does not exist on Front")
            return

        if action.startswith("custom."):
            custom_name = action[len("custom."):]
            if not custom_name or custom_name.strip() != custom_name:
                self.error(path, "custom action requires a non-empty name without surrounding whitespace")
            return

        self.error(
            path,
            "references unknown action {!r}; use custom.<name> for custom actions".format(action),
        )

    def _validate_references(self):
        for field_name in self.field_content:
            if field_name not in self.referenced_fields:
                self.error(
                    "field_content." + str(field_name),
                    "is declared but never referenced",
                )

    def _validate_task_results(self):
        seen_results = set()
        for target, path in self.back_results:
            if target in seen_results:
                self.error(path + ".for", "duplicates another result for task {!r}".format(target))
                continue
            seen_results.add(target)
            task = self.front_tasks.get(target)
            if task is None:
                self.error(
                    path + ".for",
                    "must reference exactly one task on Front",
                )
            elif task[0] == "reveal":
                self.error(
                    path + ".for",
                    "cannot reference Reveal; Reveal does not produce a task result",
                )

    def _validate_randomized_content(self):
        for component_id, nodes in self.randomized_content.items():
            if len(nodes) != 2:
                self.error(
                    nodes[0][4] + ".id",
                    "randomized content ID {!r} must have one Front selector and one Back restore".format(
                        component_id
                    ),
                )
                continue
            front = [node for node in nodes if node[0] == "front"]
            back = [node for node in nodes if node[0] == "back"]
            if len(front) != 1 or len(back) != 1:
                self.error(
                    nodes[0][4] + ".id",
                    "must pair one Front selector with one Back restore",
                )
                continue
            front_node, back_node = front[0], back[0]
            if front_node[1] != "random_one" or back_node[1] != "restore":
                self.error(
                    nodes[0][4] + ".presentation.select",
                    "must use random_one on Front and restore on Back",
                )
            if front_node[2] != back_node[2]:
                self.error(
                    back_node[4] + ".source",
                    "must use the same source field as its Front selector",
                )
            if front_node[3] != back_node[3]:
                self.error(
                    back_node[4] + ".render",
                    "must match the Front selector render mode",
                )
            if component_id in self.front_tasks:
                self.error(
                    front_node[4] + ".id",
                    "must not collide with a task ID",
                )

    def _validate_local_config(self):
        local_config = self.config.get("local_config")
        if local_config is None:
            return
        if not isinstance(local_config, Mapping):
            self.error("local_config", "must be an object")
            return
        self._check_properties(
            local_config, {"field"}, "local_config", required={"field"}
        )
        field_name = local_config.get("field")
        if not self._valid_field_name(field_name):
            self.error("local_config.field", "must be a valid Anki field name")
            return
        if field_name in self.referenced_fields or field_name in self.field_content:
            self.error(
                "local_config.field",
                "must be separate from all referenced data fields",
            )

    def _validate_javascript(self):
        resource = self.config.get("javascript")
        if resource is None:
            return
        if not isinstance(resource, str) or not resource.strip():
            self.error("javascript", "must be a non-empty relative path")
            return
        posix_path = PurePosixPath(resource)
        windows_path = PureWindowsPath(resource)
        if (
            posix_path.is_absolute()
            or windows_path.is_absolute()
            or bool(windows_path.drive)
        ):
            self.error("javascript", "must be relative to template.json")

    @staticmethod
    def _valid_field_name(value):
        return isinstance(value, str) and bool(_FIELD_NAME_RE.fullmatch(value))

    @staticmethod
    def _valid_component_id(value):
        return isinstance(value, str) and bool(_COMPONENT_ID_RE.fullmatch(value))
