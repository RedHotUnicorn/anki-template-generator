"""Validation and normalization for Component Mode."""

import re
from pathlib import Path

from anki_template_generator.components.registry import (
    COMPONENT_REGISTRY,
)
from anki_template_generator.config.common import (
    COMPONENT_SCHEMA_VERSION,
    must_mapping,
    must_string,
)


def validate_component_config(config):
    must_mapping(config, "config")
    if config.get("mode") not in (None, "component"):
        raise ValueError("'mode' must be 'component' when provided")
    if "schema_version" not in config:
        raise ValueError("'schema_version' is required for Component Mode")
    if (
        type(config["schema_version"]) is not int
        or config["schema_version"] != COMPONENT_SCHEMA_VERSION
    ):
        raise ValueError(
            "'schema_version' must be {} for Component Mode".format(
                COMPONENT_SCHEMA_VERSION
            )
        )
    allowed_config_keys = {
        "mode", "schema_version", "name", "theme", "front", "back", "fields",
        "field_content",
        "header", "interaction", "javascript", "local_config",
    }
    unknown_keys = sorted(set(config) - allowed_config_keys)
    if unknown_keys:
        raise ValueError("Unsupported component config key(s): {}".format(", ".join(unknown_keys)))
    if "fields" in config:
        raise ValueError("'fields' is inferred from component field references")

    field_content = config.get("field_content", {})
    must_mapping(field_content, "field_content")
    normalized_field_content = {}
    for field_name, descriptor in field_content.items():
        field_path = "field_content.{}".format(field_name)
        must_string(field_name, "field_content field name")
        if any(char in field_name for char in "{}<>") or any(
            ord(char) < 32 for char in field_name
        ):
            raise ValueError("'{}' contains unsupported characters".format(field_path))
        must_mapping(descriptor, field_path)
        unknown_content_keys = sorted(
            set(descriptor) - {
                "format", "shape", "separator",
                "row_separator", "column_separator", "columns",
            }
        )
        if unknown_content_keys:
            raise ValueError(
                "Unsupported option(s) in {}: {}".format(
                    field_path, ", ".join(unknown_content_keys)
                )
            )

        content_format = descriptor.get("format")
        if content_format not in ("anki_html", "delimited"):
            raise ValueError(
                "'{}.format' must be 'anki_html' or 'delimited'".format(field_path)
            )
        shape = descriptor.get("shape")
        if shape not in ("single", "list", "document", "table"):
            raise ValueError(
                "'{}.shape' must be 'single', 'list', 'document', or 'table'".format(
                    field_path
                )
            )

        if content_format == "anki_html":
            if shape not in ("single", "document"):
                raise ValueError(
                    "'{}.shape' must be 'single' or 'document' for anki_html".format(
                        field_path
                    )
                )
            unsupported = {"separator", "row_separator",
                           "column_separator", "columns"} & set(descriptor)
            if unsupported:
                raise ValueError(
                    "'{}' does not accept delimited options for anki_html".format(
                        field_path
                    )
                )
            normalized_field_content[field_name] = {
                "format": content_format,
                "shape": shape,
            }
        elif shape == "list":
            if "row_separator" in descriptor or "column_separator" in descriptor or "columns" in descriptor:
                raise ValueError(
                    "'{}' accepts only 'separator' for list-shaped delimited content".format(
                        field_path
                    )
                )
            separator = descriptor.get("separator")
            if not isinstance(separator, str) or separator == "":
                raise ValueError(
                    "'{}.separator' must be a non-empty string for delimited".format(
                        field_path
                    )
                )
            normalized_field_content[field_name] = {
                "format": content_format,
                "shape": shape,
                "separator": separator,
            }
        elif shape == "table":
            if "separator" in descriptor:
                raise ValueError(
                    "'{}' uses 'row_separator' and 'column_separator' for table-shaped content".format(
                        field_path
                    )
                )
            row_separator = descriptor.get("row_separator", "\n|")
            column_separator = descriptor.get("column_separator", "~")
            if not isinstance(row_separator, str) or not row_separator:
                raise ValueError(
                    "'{}.row_separator' must be a non-empty string".format(field_path)
                )
            if not isinstance(column_separator, str) or not column_separator:
                raise ValueError(
                    "'{}.column_separator' must be a non-empty string".format(field_path)
                )
            if row_separator in column_separator or column_separator in row_separator:
                raise ValueError(
                    "'{}.row_separator' and 'column_separator' must not contain each other".format(
                        field_path
                    )
                )
            columns = descriptor.get("columns")
            if not isinstance(columns, list) or len(columns) < 2:
                raise ValueError(
                    "'{}.columns' must contain at least two column definitions".format(
                        field_path
                    )
                )
            normalized_columns = []
            seen_column_names = set()
            for column_index, column in enumerate(columns):
                column_path = "{}.columns[{}]".format(field_path, column_index)
                must_mapping(column, column_path)
                unknown_column_keys = sorted(set(column) - {"name", "type"})
                if unknown_column_keys:
                    raise ValueError(
                        "Unsupported option(s) in {}: {}".format(
                            column_path, ", ".join(unknown_column_keys)
                        )
                    )
                column_name = column.get("name")
                must_string(column_name, column_path + ".name")
                if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", column_name):
                    raise ValueError(
                        "'{}.name' must be a simple column identifier".format(column_path)
                    )
                if column_name in seen_column_names:
                    raise ValueError(
                        "Duplicate column name {!r} in {}".format(column_name, field_path)
                    )
                seen_column_names.add(column_name)
                column_type = column.get("type", "text")
                if column_type not in ("text", "boolean", "number"):
                    raise ValueError(
                        "'{}.type' must be 'text', 'boolean', or 'number'".format(
                            column_path
                        )
                    )
                normalized_columns.append(
                    {"name": column_name, "type": column_type}
                )
            normalized_field_content[field_name] = {
                "format": content_format,
                "shape": shape,
                "row_separator": row_separator,
                "column_separator": column_separator,
                "columns": normalized_columns,
            }
        else:
            raise ValueError(
                "'{}.shape' must be 'list' or 'table' for delimited".format(field_path)
            )

    name = config.get("name")
    must_string(name, "name")
    if name in (".", "..") or any(
        separator in name for separator in ("/", "\\")
    ) or any(ord(char) < 32 for char in name):
        raise ValueError("'name' must be a single directory name")
    theme = config.get("theme", "editorial")
    if theme != "editorial":
        raise ValueError("'theme' must be 'editorial'")

    field_names = []
    field_content_consumers = set()
    normalized_sides = {}
    regex_input_ids = {}
    collection_id_configs = {}
    categorize_ids = {}
    categorize_components = []
    sequence_ids = {}
    sequence_components = []
    for side in ("front", "back"):
        components = config.get(side)
        if not isinstance(components, list):
            raise ValueError("'{}' must be an array of components".format(side))
        normalized = []
        action_scopes = set()
        for index, component in enumerate(components):
            label = "{}[{}]".format(side, index)
            must_mapping(component, label)
            component_type = component.get("type")
            component_definition = (
                COMPONENT_REGISTRY.get(component_type)
                if isinstance(component_type, str)
                else None
            )
            if component_definition is None:
                raise ValueError(
                    "'{}.type' must be one of: {}".format(
                        label, ", ".join(sorted(COMPONENT_REGISTRY))
                    )
                )
            field_name = component.get("field")
            if component_type in (
                "answer_reveal", "categorize", "categorize_reveal", "sequence_reveal"
            ):
                if field_name is not None:
                    raise ValueError("'{}.field' is not used by {}".format(label, component_type))
            else:
                must_string(field_name, label + ".field")
                if any(char in field_name for char in "{}<>") or any(
                    ord(char) < 32 for char in field_name
                ):
                    raise ValueError("'{}.field' contains unsupported characters".format(label))
                if field_name not in field_names:
                    field_names.append(field_name)

            allowed_component_keys = {"type", "field"} | set(
                component_definition.allowed_options
            )
            normalized_component = dict(component)
            if component_definition.repeatable:
                for field_option in ("separator",):
                    if field_option in component:
                        raise ValueError(
                            "'{}.{}' belongs in 'field_content.{}'".format(
                                label, field_option, field_name
                            )
                        )
            if component_type == "categorize":
                if side != "front":
                    raise ValueError("'categorize' is only valid on the Front side")
                component_id = component.get("id")
                if not isinstance(component_id, str) or not re.fullmatch(
                    r"[a-z][a-z0-9_-]*", component_id
                ):
                    raise ValueError(
                        "'{}.id' is required and must use lowercase letters, digits, '_' or '-' and start with a letter".format(label)
                    )
                if component_id in categorize_ids:
                    raise ValueError("Duplicate Categorize id {!r}; ids must be unique".format(component_id))
                facts_field = component.get("facts_field")
                must_string(facts_field, label + ".facts_field")
                if any(char in facts_field for char in "{}<>") or any(
                    ord(char) < 32 for char in facts_field
                ):
                    raise ValueError("'{}.facts_field' contains unsupported characters".format(label))
                if facts_field not in field_names:
                    field_names.append(facts_field)

                normalized_sides_config = {}
                for activity_side in ("source", "target"):
                    side_label = label + "." + activity_side
                    side_options = component.get(activity_side, {})
                    must_mapping(side_options, side_label)
                    unknown_side_options = sorted(
                        set(side_options) - {"label", "dimension_field", "distractors_field"}
                    )
                    if unknown_side_options:
                        raise ValueError(
                            "Unsupported option(s) in {}: {}".format(
                                side_label, ", ".join(unknown_side_options)
                            )
                        )
                    display_label = side_options.get("label", activity_side.capitalize())
                    must_string(display_label, side_label + ".label")
                    if not display_label.strip():
                        raise ValueError("'{}.label' must not be empty".format(side_label))
                    normalized_side = {"label": display_label}
                    for field_option in ("dimension_field", "distractors_field"):
                        referenced_field = side_options.get(field_option)
                        if referenced_field is not None:
                            must_string(referenced_field, side_label + "." + field_option)
                            if any(char in referenced_field for char in "{}<>") or any(
                                ord(char) < 32 for char in referenced_field
                            ):
                                raise ValueError(
                                    "'{}.{}' contains unsupported characters".format(
                                        side_label, field_option
                                    )
                                )
                            normalized_side[field_option] = referenced_field
                            if referenced_field not in field_names:
                                field_names.append(referenced_field)
                    normalized_sides_config[activity_side] = normalized_side

                direction = component.get("direction", "source_to_target")
                if direction not in ("source_to_target", "target_to_source"):
                    raise ValueError(
                        "'{}.direction' must be 'source_to_target' or 'target_to_source'".format(label)
                    )
                selection = component.get("selection", {"mode": "all"})
                must_mapping(selection, label + ".selection")
                unknown_selection = sorted(
                    set(selection) - {
                        "mode", "count", "min_per_group", "shuffle_items", "shuffle_groups"
                    }
                )
                if unknown_selection:
                    raise ValueError(
                        "Unsupported option(s) in {}.selection: {}".format(
                            label, ", ".join(unknown_selection)
                        )
                    )
                selection_mode = selection.get("mode", "all")
                if selection_mode not in ("all", "random", "balanced"):
                    raise ValueError(
                        "'{}.selection.mode' must be 'all', 'random', or 'balanced'".format(label)
                    )
                normalized_selection = {"mode": selection_mode}
                selection_count = selection.get("count")
                if selection_mode == "all":
                    if "count" in selection:
                        raise ValueError("'{}.selection.count' is not valid for mode 'all'".format(label))
                else:
                    if (
                        not isinstance(selection_count, int)
                        or isinstance(selection_count, bool)
                        or selection_count < 1
                    ):
                        raise ValueError(
                            "'{}.selection.count' must be a positive integer".format(label)
                        )
                    normalized_selection["count"] = selection_count
                min_per_group = selection.get("min_per_group", 0)
                if (
                    not isinstance(min_per_group, int)
                    or isinstance(min_per_group, bool)
                    or min_per_group < 0
                ):
                    raise ValueError(
                        "'{}.selection.min_per_group' must be a non-negative integer".format(label)
                    )
                normalized_selection["min_per_group"] = min_per_group
                for shuffle_option in ("shuffle_items", "shuffle_groups"):
                    shuffle_value = selection.get(shuffle_option, False)
                    if not isinstance(shuffle_value, bool):
                        raise ValueError(
                            "'{}.selection.{}' must be a boolean".format(label, shuffle_option)
                        )
                    normalized_selection[shuffle_option] = shuffle_value

                normalized_component.update({
                    "facts_field": facts_field,
                    "source": normalized_sides_config["source"],
                    "target": normalized_sides_config["target"],
                    "direction": direction,
                    "selection": normalized_selection,
                })
                categorize_ids[component_id] = (side, normalized_component)
                categorize_components.append(normalized_component)

            elif component_type == "categorize_reveal":
                if side != "back":
                    raise ValueError("'categorize_reveal' is only valid on the Back side")
                target_id = component.get("for")
                must_string(target_id, label + ".for")
                if not re.fullmatch(r"[a-z][a-z0-9_-]*", target_id):
                    raise ValueError(
                        "'{}.for' must reference a Categorize component id".format(label)
                    )
                normalized_component["for"] = target_id

            elif component_type == "sequence":
                if side != "front":
                    raise ValueError("'sequence' is only valid on the Front side")
                component_id = component.get("id")
                if not isinstance(component_id, str) or not re.fullmatch(
                    r"[a-z][a-z0-9_-]*", component_id
                ):
                    raise ValueError(
                        "'{}.id' is required and must use lowercase letters, digits, '_' or '-' and start with a letter".format(label)
                    )
                if component_id in sequence_ids:
                    raise ValueError("Duplicate Sequence id {!r}; ids must be unique".format(component_id))

                content_config = normalized_field_content.get(field_name)
                if content_config is not None:
                    field_content_consumers.add(field_name)
                if content_config is None:
                    raise ValueError(
                        "'{}.field' must be declared in field_content for sequence".format(label)
                    )
                if content_config["format"] != "delimited" or content_config["shape"] != "table":
                    raise ValueError(
                        "'field_content.{}' must use format 'delimited' and shape 'table' for sequence".format(
                            field_name
                        )
                    )

                schema_columns = {
                    column["name"]: column["type"]
                    for column in content_config["columns"]
                }
                position_column = component.get("position_column")
                value_column = component.get("value_column")
                must_string(position_column, label + ".position_column")
                must_string(value_column, label + ".value_column")
                if position_column not in schema_columns:
                    raise ValueError(
                        "'{}.position_column' references unknown column {!r}".format(
                            label, position_column
                        )
                    )
                if value_column not in schema_columns:
                    raise ValueError(
                        "'{}.value_column' references unknown column {!r}".format(
                            label, value_column
                        )
                    )
                if position_column == value_column:
                    raise ValueError(
                        "'{}.position_column' and 'value_column' must be different".format(label)
                    )
                if schema_columns[position_column] != "number":
                    raise ValueError(
                        "'{}.position_column' must reference a numeric column".format(label)
                    )
                if schema_columns[value_column] != "text":
                    raise ValueError(
                        "'{}.value_column' must reference a text column".format(label)
                    )
                normalized_component.update({
                    "id": component_id,
                    "position_column": position_column,
                    "value_column": value_column,
                    "field_content": content_config,
                })
                sequence_ids[component_id] = (side, normalized_component)
                sequence_components.append(normalized_component)

            elif component_type == "sequence_reveal":
                if side != "back":
                    raise ValueError("'sequence_reveal' is only valid on the Back side")
                target_id = component.get("for")
                must_string(target_id, label + ".for")
                if not re.fullmatch(r"[a-z][a-z0-9_-]*", target_id):
                    raise ValueError(
                        "'{}.for' must reference a Sequence component id".format(label)
                    )
                normalized_component["for"] = target_id

            elif component_type == "term":
                appearance = component.get("appearance", "default")
                if appearance not in ("default", "compact"):
                    raise ValueError(
                        "'{}.appearance' must be 'default' or 'compact'".format(label)
                    )
                font_size = component.get(
                    "font_size", "medium" if appearance == "compact" else "large"
                )
                if font_size not in ("small", "medium", "large", "xlarge"):
                    raise ValueError(
                        "'{}.font_size' must be 'small', 'medium', 'large', or 'xlarge'".format(label)
                    )
                normalized_component["font_size"] = font_size
            elif component_type == "regex_input":
                if "placeholder" in component:
                    placeholder = component["placeholder"]
                    must_string(placeholder, label + ".placeholder")
                    if not placeholder.strip():
                        raise ValueError("'{}.placeholder' must not be empty".format(label))
                    normalized_component["placeholder"] = placeholder

                component_id = component.get("id")
                if component_id is not None:
                    if (
                        not isinstance(component_id, str)
                        or not re.fullmatch(r"[a-z][a-z0-9_-]*", component_id)
                    ):
                        raise ValueError(
                            "'{}.id' must use lowercase letters, digits, '_' or '-' and start with a letter".format(label)
                        )
                    if component_id in regex_input_ids:
                        raise ValueError(
                            "Duplicate Regex Input id {!r}; ids must be unique".format(component_id)
                        )
                    regex_input_ids[component_id] = (side, normalized_component)

                questions_field = component.get("questions_field")
                if questions_field is not None:
                    must_string(questions_field, label + ".questions_field")
                    if any(char in questions_field for char in "{}<>") or any(
                        ord(char) < 32 for char in questions_field
                    ):
                        raise ValueError(
                            "'{}.questions_field' contains unsupported characters".format(label)
                        )
                    if questions_field == field_name:
                        raise ValueError(
                            "'{}.questions_field' must be different from 'field'".format(label)
                        )
                    if questions_field not in field_names:
                        field_names.append(questions_field)
                    questions_content = normalized_field_content.get(questions_field)
                    if questions_content is not None:
                        field_content_consumers.add(questions_field)
                    if questions_content is None:
                        raise ValueError(
                            "'{}.questions_field' must be declared in field_content".format(label)
                        )
                    if (
                        questions_content["format"] != "delimited"
                        or questions_content["shape"] != "list"
                    ):
                        raise ValueError(
                            "'field_content.{}' must use format 'delimited' and shape 'list' "
                            "for regex_input questions".format(questions_field)
                        )
                    normalized_component["questions_field_content"] = questions_content
            elif component_type == "answer_reveal":
                if side != "back":
                    raise ValueError("'answer_reveal' is only valid on the Back side")
                target_id = component.get("for")
                must_string(target_id, label + ".for")
                if not re.fullmatch(r"[a-z][a-z0-9_-]*", target_id):
                    raise ValueError(
                        "'{}.for' must reference a Regex Input id".format(label)
                    )
                normalized_component["for"] = target_id
            if component_definition.repeatable:
                content_config = normalized_field_content.get(field_name)
                if content_config is not None:
                    field_content_consumers.add(field_name)
                if content_config is None:
                    raise ValueError(
                        "'{}.field' must be declared in field_content for repeatable components".format(
                            label
                        )
                    )
                is_collection = component_type == "collection"
                expected_shape = "table" if is_collection else "list"
                if (
                    content_config["format"] != "delimited"
                    or content_config["shape"] != expected_shape
                ):
                    raise ValueError(
                        "'field_content.{}' must use format 'delimited' and shape '{}' for {}".format(
                            field_name, expected_shape, component_type
                        )
                    )
                normalized_component["field_content"] = content_config
                default_item_style = component_definition.default_item_style
                component_id = component.get("id")
                if is_collection:
                    if not isinstance(component_id, str) or not re.fullmatch(
                        r"[a-z][a-z0-9_-]*", component_id
                    ):
                        raise ValueError(
                            "'{}.id' is required and must use lowercase letters, digits, '_' or '-' and start with a letter".format(label)
                        )
                    selection = component.get("selection", {"mode": "all"})
                    must_mapping(selection, label + ".selection")
                    unknown_selection_keys = sorted(set(selection) - {"mode", "count"})
                    if unknown_selection_keys:
                        raise ValueError(
                            "Unsupported option(s) in {}.selection: {}".format(
                                label, ", ".join(unknown_selection_keys)
                            )
                        )
                    selection_mode = selection.get("mode", "all")
                    if selection_mode not in ("all", "random", "balanced", "all_correct"):
                        raise ValueError(
                            "'{}.selection.mode' must be 'all', 'random', 'balanced', or 'all_correct'".format(label)
                        )
                    normalized_selection = {"mode": selection_mode}
                    selection_count = selection.get("count")
                    if selection_mode == "all":
                        if "count" in selection:
                            raise ValueError(
                                "'{}.selection.count' is not valid for mode 'all'".format(label)
                            )
                    else:
                        if (
                            not isinstance(selection_count, int)
                            or isinstance(selection_count, bool)
                            or selection_count < 1
                        ):
                            raise ValueError(
                                "'{}.selection.count' must be a positive integer".format(label)
                            )
                        normalized_selection["count"] = selection_count
                    boolean_columns = [
                        column["name"] for column in content_config["columns"]
                        if column["type"] == "boolean"
                    ]
                    if selection_mode in ("balanced", "all_correct") and len(boolean_columns) != 1:
                        raise ValueError(
                            "'{}.selection.mode' requires exactly one boolean column".format(label)
                        )
                    show_columns = component.get(
                        "show_columns",
                        [column["name"] for column in content_config["columns"]],
                    )
                    if not isinstance(show_columns, list) or not show_columns:
                        raise ValueError("'{}.show_columns' must be a non-empty array".format(label))
                    schema_names = {column["name"] for column in content_config["columns"]}
                    seen_show_columns = set()
                    for column_name in show_columns:
                        must_string(column_name, label + ".show_columns[]")
                        if column_name not in schema_names:
                            raise ValueError(
                                "'{}.show_columns' references unknown column {!r}".format(
                                    label, column_name
                                )
                            )
                        if column_name in seen_show_columns:
                            raise ValueError(
                                "'{}.show_columns' contains duplicate column {!r}".format(
                                    label, column_name
                                )
                            )
                        seen_show_columns.add(column_name)
                    order = component.get("order", "random")
                    if isinstance(order, dict):
                        must_mapping(order, label + ".order")
                        unknown_order_keys = sorted(set(order) - {"by", "direction"})
                        if unknown_order_keys:
                            raise ValueError(
                                "Unsupported option(s) in {}.order: {}".format(
                                    label, ", ".join(unknown_order_keys)
                                )
                            )
                        order_by = order.get("by")
                        must_string(order_by, label + ".order.by")
                        if order_by not in schema_names:
                            raise ValueError(
                                "'{}.order.by' references unknown column {!r}".format(
                                    label, order_by
                                )
                            )
                        order_direction = order.get("direction", "asc")
                        if order_direction not in ("asc", "desc"):
                            raise ValueError(
                                "'{}.order.direction' must be 'asc' or 'desc'".format(label)
                            )
                        order = {"by": order_by, "direction": order_direction}
                    elif order not in ("random", "original"):
                        raise ValueError(
                            "'{}.order' must be 'random', 'original', or a column sort object".format(label)
                        )
                    shared_config = {
                        "field": field_name,
                        "selection": normalized_selection,
                    }
                    previous_shared_config = collection_id_configs.get(component_id)
                    if previous_shared_config is not None and previous_shared_config != shared_config:
                        raise ValueError(
                            "Collection id {!r} must use the same field and selection on Front and Back".format(
                                component_id
                            )
                        )
                    collection_id_configs[component_id] = shared_config
                    normalized_component["selection"] = normalized_selection
                    normalized_component["show_columns"] = list(show_columns)
                    item_style = "collection"
                else:
                    order = component.get("order", "random")
                    if order not in ("random", "original"):
                        raise ValueError(
                            "'{}.order' must be 'random' or 'original'".format(label)
                        )
                    item_style = component.get("item_style", default_item_style)
                    if not isinstance(item_style, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", item_style):
                        raise ValueError("'{}.item_style' must contain only letters, digits, '_' or '-'".format(label))
                    if component_id is not None and (
                        not isinstance(component_id, str)
                        or not re.fullmatch(r"[a-z][a-z0-9_-]*", component_id)
                    ):
                        raise ValueError(
                            "'{}.id' must use lowercase letters, digits, '_' or '-' and start with a letter".format(label)
                        )
                action_scope = component_id or re.sub(
                    r"[^a-z0-9_-]+", "-", field_name.lower()
                ).strip("-")
                if not action_scope:
                    action_scope = "list-{}-{}".format(side, index + 1)
                if action_scope in action_scopes:
                    raise ValueError(
                        "Duplicate repeatable action scope {!r} on {}; assign distinct component ids".format(
                            action_scope, side
                        )
                    )
                action_scopes.add(action_scope)
                if "display" in component:
                    if "limit" in component or "overflow" in component:
                        raise ValueError(
                            "'{}.display' cannot be combined with legacy 'limit' or 'overflow'".format(label)
                        )
                    display = component["display"]
                    must_mapping(display, label + ".display")
                    unknown_display_keys = sorted(
                        set(display) - {"mode", "count", "initial_visible", "limit"}
                    )
                    if unknown_display_keys:
                        raise ValueError(
                            "Unsupported option(s) in {}.display: {}".format(
                                label, ", ".join(unknown_display_keys)
                            )
                        )
                    display_mode = display.get("mode", "expand")
                    if display_mode not in ("all", "limit", "expand", "step"):
                        raise ValueError(
                            "'{}.display.mode' must be 'all', 'limit', 'expand', or 'step'".format(label)
                        )
                    if "count" in display and (
                        "initial_visible" in display or "limit" in display
                    ):
                        raise ValueError(
                            "'{}.display.count' cannot be combined with 'initial_visible' or 'limit'".format(label)
                        )
                    if "count" in display:
                        # Compatibility with the first Component Mode display API.
                        if display_mode == "expand":
                            initial_visible = display["count"]
                            max_items = None
                        elif display_mode == "limit":
                            initial_visible = None
                            max_items = display["count"]
                        else:
                            raise ValueError(
                                "'{}.display.count' is only valid for 'limit' and 'expand'".format(label)
                            )
                    elif display_mode == "expand":
                        initial_visible = display.get("initial_visible", 1)
                        max_items = display.get("limit")
                    elif display_mode == "limit":
                        initial_visible = None
                        max_items = display.get("limit")
                    else:
                        initial_visible = None
                        max_items = None
                        if "initial_visible" in display or "limit" in display:
                            raise ValueError(
                                "'{}.display.initial_visible' and 'limit' are only valid for 'expand' or 'limit'".format(label)
                            )

                    if display_mode == "limit" and max_items is None:
                        raise ValueError("'{}.display.limit' is required for mode 'limit'".format(label))
                    for count_name, count_value in (
                        ("initial_visible", initial_visible), ("limit", max_items)
                    ):
                        if count_value is not None and (
                            not isinstance(count_value, int)
                            or isinstance(count_value, bool)
                            or count_value < 1
                        ):
                            raise ValueError(
                                "'{}.display.{}' must be a positive integer".format(label, count_name)
                            )
                    if (
                        display_mode == "expand"
                        and max_items is not None
                        and max_items < initial_visible
                    ):
                        raise ValueError(
                            "'{}.display.limit' cannot be less than 'initial_visible'".format(label)
                        )
                    legacy_overflow = {
                        "all": "all", "limit": "hide", "expand": "expand", "step": "all"
                    }[display_mode]
                else:
                    has_legacy_display = "limit" in component or "overflow" in component
                    limit = component.get("limit", "all")
                    if limit != "all" and (
                        not isinstance(limit, int) or isinstance(limit, bool) or limit < 1
                    ):
                        raise ValueError("'{}.limit' must be a positive integer or 'all'".format(label))
                    if not has_legacy_display:
                        display_mode = "expand"
                        initial_visible = 1
                        max_items = None
                        legacy_overflow = "expand"
                    else:
                        legacy_overflow = component.get(
                            "overflow", "all" if limit == "all" else "hide"
                        )
                        allowed_overflows = ("all",) if limit == "all" else ("hide", "expand")
                        if legacy_overflow not in allowed_overflows:
                            raise ValueError(
                                "'{}.overflow' must be one of: {}".format(
                                    label, ", ".join(allowed_overflows)
                                )
                            )
                        display_mode = (
                            "limit" if legacy_overflow == "hide" else legacy_overflow
                        )
                        if display_mode == "expand":
                            initial_visible = limit
                            max_items = None
                        elif display_mode == "limit":
                            initial_visible = None
                            max_items = limit
                        else:
                            initial_visible = None
                            max_items = None
                normalized_component.update(
                    {
                        "display_mode": display_mode,
                        "initial_visible": initial_visible,
                        "display_limit": max_items,
                        "legacy_overflow": legacy_overflow,
                        "item_style": item_style,
                        "action_scope": action_scope,
                        "order": order,
                    }
                )

            elif component_definition.requires_list_content:
                content_config = normalized_field_content.get(field_name)
                if content_config is not None:
                    field_content_consumers.add(field_name)
                if content_config is None:
                    raise ValueError(
                        "'{}.field' must be declared in field_content for {}".format(
                            label, component_type
                        )
                    )
                if (
                    content_config["format"] != "delimited"
                    or content_config["shape"] != "list"
                ):
                    raise ValueError(
                        "'field_content.{}' must use format 'delimited' and shape 'list' "
                        "for {}".format(field_name, component_type)
                    )
                normalized_component["field_content"] = content_config
                order = component.get("order", "original")
                if order not in ("random", "original"):
                    raise ValueError(
                        "'{}.order' must be 'random' or 'original'".format(label)
                    )
                behavior = component.get("behavior", "stop")
                if behavior not in ("stop", "cycle"):
                    raise ValueError(
                        "'{}.behavior' must be 'stop' or 'cycle'".format(label)
                    )
                placeholder = component.get("placeholder", "?")
                must_string(placeholder, label + ".placeholder")
                if not placeholder.strip():
                    raise ValueError("'{}.placeholder' must not be empty".format(label))
                normalized_component.update(
                    {"behavior": behavior, "placeholder": placeholder, "order": order}
                )

            elif field_name in normalized_field_content and component_type in ("term", "rich_content"):
                content_config = normalized_field_content[field_name]
                field_content_consumers.add(field_name)
                expected_shape = "single" if component_type == "term" else "document"
                if (
                    content_config["format"] != "anki_html"
                    or content_config["shape"] != expected_shape
                ):
                    raise ValueError(
                        "'field_content.{}' must use format 'anki_html' and shape '{}' for {}".format(
                            field_name, expected_shape, component_type
                        )
                    )
                normalized_component["field_content"] = content_config

            if (
                "label" in component
                and "label" in component_definition.allowed_options
            ):
                empty_label_allowed = component_type in {
                    "definition_list", "example_list", "mnemonic", "rich_content"
                }
                if empty_label_allowed:
                    if not isinstance(component["label"], str):
                        raise ValueError("'{}.label' must be a string".format(label))
                else:
                    must_string(component["label"], label + ".label")
                    if not component["label"].strip():
                        raise ValueError("'{}.label' must not be empty".format(label))
            if "show_field_name" in component:
                if not isinstance(component["show_field_name"], bool):
                    raise ValueError("'{}.show_field_name' must be a boolean".format(label))
                normalized_component["show_field_name"] = component["show_field_name"]
            if "show_label" in component:
                if not isinstance(component["show_label"], bool):
                    raise ValueError("'{}.show_label' must be a boolean".format(label))
                normalized_component["show_label"] = component["show_label"]

            unknown_component_keys = sorted(set(component) - allowed_component_keys)
            if unknown_component_keys:
                raise ValueError(
                    "Unsupported option(s) in {}: {}".format(
                        label, ", ".join(unknown_component_keys)
                    )
                )
            normalized.append(normalized_component)
        normalized_sides[side] = normalized

    categorize_reveals = [
        component
        for component in normalized_sides["back"]
        if component["type"] == "categorize_reveal"
    ]
    if categorize_components or categorize_reveals:
        if len(categorize_components) != 1:
            raise ValueError("Categorize currently supports exactly one component on Front")
        if len(categorize_reveals) != 1:
            raise ValueError("Categorize requires exactly one categorize_reveal component on Back")
        reveal = categorize_reveals[0]
        target = categorize_ids.get(reveal["for"])
        if target is None or target[0] != "front":
            raise ValueError(
                "'categorize_reveal.for' must reference a Categorize component with the same id on Front"
            )
        reveal["activity_config"] = target[1]

    sequence_reveals = [
        component
        for component in normalized_sides["back"]
        if component["type"] == "sequence_reveal"
    ]
    if sequence_components or sequence_reveals:
        if len(sequence_components) != 1:
            raise ValueError("Sequence currently supports exactly one component on Front")
        if len(sequence_reveals) != 1:
            raise ValueError("Sequence requires exactly one sequence_reveal component on Back")
        reveal = sequence_reveals[0]
        target = sequence_ids.get(reveal["for"])
        if target is None or target[0] != "front":
            raise ValueError(
                "'sequence_reveal.for' must reference a Sequence component with the same id on Front"
            )
        reveal["sequence_config"] = target[1]

    answer_reveals = [
        component
        for component in normalized_sides["back"]
        if component["type"] == "answer_reveal"
    ]
    for index, answer_reveal in enumerate(normalized_sides["back"]):
        if answer_reveal["type"] != "answer_reveal":
            continue
        label = "back[{}]".format(index)
        target = regex_input_ids.get(answer_reveal["for"])
        if target is None or target[0] != "front":
            raise ValueError(
                "'{}.for' must reference a Regex Input with the same id on Front".format(label)
            )
        regex_input = target[1]
        questions_field = regex_input.get("questions_field")
        if not questions_field:
            raise ValueError(
                "'{}.for' must reference a Regex Input with 'questions_field'".format(label)
            )
        answer_reveal["questions_field"] = questions_field
        answer_reveal["questions_field_content"] = regex_input["questions_field_content"]
        answer_reveal["regex_field"] = regex_input["field"]

    if answer_reveals:
        front_regex_inputs = [
            component
            for component in normalized_sides["front"]
            if component["type"] == "regex_input"
        ]
        back_terms = [
            component
            for component in normalized_sides["back"]
            if component["type"] == "term"
        ]
        if len(answer_reveals) != 1:
            raise ValueError(
                "Answer Reveal currently supports exactly one component per template"
            )
        if len(front_regex_inputs) != 1:
            raise ValueError(
                "Answer Reveal requires exactly one Regex Input component on Front"
            )
        if len(back_terms) != 1:
            raise ValueError(
                "Answer Reveal requires exactly one Term component on Back"
            )

    header_field_names = set()
    header_config = config.get("header")
    header = {"enabled": False, "show_on": [], "items": []}
    if header_config is not None:
        must_mapping(header_config, "header")
        unknown_header_keys = sorted(set(header_config) - {"enabled", "show_on", "items"})
        if unknown_header_keys:
            raise ValueError(
                "Unsupported option(s) in header: {}".format(", ".join(unknown_header_keys))
            )
        enabled = header_config.get("enabled", True)
        if not isinstance(enabled, bool):
            raise ValueError("'header.enabled' must be a boolean")
        show_on = header_config.get("show_on", ["front", "back"])
        if (
            not isinstance(show_on, list)
            or any(side not in ("front", "back") for side in show_on)
            or len(show_on) != len(set(show_on))
        ):
            raise ValueError("'header.show_on' must be a unique array containing 'front' and/or 'back'")
        items = header_config.get("items", [])
        if not isinstance(items, list):
            raise ValueError("'header.items' must be an array")
        normalized_items = []
        for index, item in enumerate(items):
            item_label = "header.items[{}]".format(index)
            must_mapping(item, item_label)
            item_type = item.get("type")
            if item_type == "text":
                allowed_item_keys = {"type", "text", "position", "style"}
                must_string(item.get("text"), item_label + ".text")
            elif item_type == "field":
                allowed_item_keys = {"type", "field", "position", "style"}
                header_field = item.get("field")
                must_string(header_field, item_label + ".field")
                if any(char in header_field for char in "{}<>") or any(
                    ord(char) < 32 for char in header_field
                ):
                    raise ValueError("'{}.field' contains unsupported characters".format(item_label))
                if enabled and header_field not in field_names:
                    field_names.append(header_field)
                    header_field_names.add(header_field)
                elif enabled:
                    header_field_names.add(header_field)
            else:
                raise ValueError("'{}.type' must be 'text' or 'field'".format(item_label))
            unknown_item_keys = sorted(set(item) - allowed_item_keys)
            if unknown_item_keys:
                raise ValueError(
                    "Unsupported option(s) in {}: {}".format(
                        item_label, ", ".join(unknown_item_keys)
                    )
                )
            position = item.get("position", "left")
            if position not in ("left", "center", "right"):
                raise ValueError("'{}.position' must be 'left', 'center', or 'right'".format(item_label))
            style = item.get("style")
            if style is not None and (
                not isinstance(style, str)
                or not re.fullmatch(r"[A-Za-z0-9_-]+", style)
            ):
                raise ValueError("'{}.style' must contain only letters, digits, '_' or '-'".format(item_label))
            normalized_item = dict(item)
            normalized_item["position"] = position
            if style is not None:
                normalized_item["style"] = style
            normalized_items.append(normalized_item)
        header = {"enabled": enabled, "show_on": show_on, "items": normalized_items}

    if "local_config" in config:
        local_config_config = config["local_config"]
        must_mapping(local_config_config, "local_config")
        unknown_local_config_keys = sorted(
            set(local_config_config) - {"field"}
        )
        if unknown_local_config_keys:
            raise ValueError(
                "Unsupported option(s) in local_config: {}".format(
                    ", ".join(unknown_local_config_keys)
                )
            )
        local_config_field = local_config_config.get("field")
        must_string(local_config_field, "local_config.field")
        if any(char in local_config_field for char in "{}<>") or any(
            ord(char) < 32 for char in local_config_field
        ):
            raise ValueError("'local_config.field' contains unsupported characters")
        if local_config_field in field_names:
            raise ValueError(
                "'local_config.field' must be separate from component and header fields"
            )
        if local_config_field in normalized_field_content:
            raise ValueError(
                "'local_config.field' cannot also be declared in 'field_content'"
            )
        field_names.append(local_config_field)

    for field_name, content_config in normalized_field_content.items():
        if field_name not in field_names:
            raise ValueError(
                "'field_content.{}' refers to an unused field".format(field_name)
            )
        if field_name not in field_content_consumers and field_name not in header_field_names:
            raise ValueError(
                "'field_content.{}' is not used by a component that supports field_content".format(
                    field_name
                )
            )
        if field_name in header_field_names and (
            content_config["format"] != "anki_html"
            or content_config["shape"] != "single"
        ):
            raise ValueError(
                "'field_content.{}' must use format 'anki_html' and shape 'single' when used in header".format(
                    field_name
                )
            )

    javascript_path = config.get("javascript")
    if javascript_path is not None:
        must_string(javascript_path, "javascript")
        if Path(javascript_path).is_absolute():
            raise ValueError("'javascript' must be relative to template.json")

    interaction = None
    if "interaction" in config:
        interaction_config = config["interaction"]
        must_mapping(interaction_config, "interaction")
        unknown_interaction_keys = sorted(
            set(interaction_config) - {"keyboard", "user_actions", "debug"}
        )
        if unknown_interaction_keys:
            raise ValueError(
                "Unsupported option(s) in interaction: {}".format(
                    ", ".join(unknown_interaction_keys)
                )
            )

        available_scoped_actions = {}
        for side_components in normalized_sides.values():
            for component in side_components:
                if not COMPONENT_REGISTRY[component["type"]].repeatable:
                    continue
                actions = available_scoped_actions.setdefault(
                    component["action_scope"], set()
                )
                if component["display_mode"] == "step":
                    actions.update(("next", "previous"))
                if component["display_mode"] == "expand":
                    actions.update(("next", "previous", "expand"))

        has_active_lists = any(
            "next" in actions for actions in available_scoped_actions.values()
        )
        has_hints = any(
            component["type"] == "hint"
            for side_components in normalized_sides.values()
            for component in side_components
        )
        has_active_navigation_components = has_active_lists or has_hints

        def validate_interaction_action(action, label):
            must_string(action, label)
            if action in (
                "audio.replay",
                "card.scroll_up",
                "card.scroll_down",
                "card.section_next",
                "card.section_previous",
                "diagnostics.toggle",
            ):
                return
            activity_actions = {
                "activity.group_previous",
                "activity.group_next",
                "activity.question_previous",
                "activity.question_next",
                "activity.answer_toggle",
                "activity.overview_toggle",
            }
            if categorize_components and action in activity_actions:
                return
            sequence_actions = {
                "sequence.item_focus_previous",
                "sequence.item_focus_next",
                "sequence.item_move_up",
                "sequence.item_move_down",
            }
            if sequence_components and action in sequence_actions:
                return
            if action in ("list.active.next", "list.active.previous") and has_active_navigation_components:
                return
            if action.startswith("custom.") and re.fullmatch(
                r"custom\.[A-Za-z_$][A-Za-z0-9_$]*", action
            ):
                return
            if "." in action:
                scope, action_name = action.rsplit(".", 1)
                if action_name in available_scoped_actions.get(scope, set()):
                    return
            raise ValueError("'{}' references an unavailable action {!r}".format(label, action))

        keyboard = interaction_config.get("keyboard", [])
        if not isinstance(keyboard, list):
            raise ValueError("'interaction.keyboard' must be an array")
        normalized_keyboard = []
        seen_chords = set()
        for index, binding in enumerate(keyboard):
            label = "interaction.keyboard[{}]".format(index)
            must_mapping(binding, label)
            allowed_binding_keys = {
                "key", "action", "ctrl", "alt", "shift", "prevent_default"
            }
            unknown_binding_keys = sorted(set(binding) - allowed_binding_keys)
            if unknown_binding_keys:
                raise ValueError(
                    "Unsupported option(s) in {}: {}".format(
                        label, ", ".join(unknown_binding_keys)
                    )
                )
            key = binding.get("key")
            must_string(key, label + ".key")
            if len(key) > 30 or any(ord(char) < 32 and char != "\t" for char in key):
                raise ValueError("'{}.key' must be a browser keyboard key name".format(label))
            action = binding.get("action")
            validate_interaction_action(action, label + ".action")
            normalized_binding = {"key": key, "action": action}
            for modifier in ("ctrl", "alt", "shift", "prevent_default"):
                value = binding.get(modifier, False)
                if not isinstance(value, bool):
                    raise ValueError("'{}.{}' must be a boolean".format(label, modifier))
                normalized_binding[modifier] = value
            canonical_key = key.lower() if len(key) == 1 else key
            chord = (
                canonical_key,
                normalized_binding["ctrl"],
                normalized_binding["alt"],
                normalized_binding["shift"],
            )
            if chord in seen_chords:
                raise ValueError("Duplicate keyboard chord in {}: {!r}".format(label, key))
            seen_chords.add(chord)
            normalized_keyboard.append(normalized_binding)

        user_actions_config = interaction_config.get("user_actions", {})
        must_mapping(user_actions_config, "interaction.user_actions")
        normalized_user_actions = {}
        for slot, action in user_actions_config.items():
            if slot not in {str(number) for number in range(1, 9)}:
                raise ValueError("'interaction.user_actions' keys must be strings '1' through '8'")
            validate_interaction_action(action, "interaction.user_actions." + slot)
            normalized_user_actions[slot] = action
        debug_enabled = interaction_config.get("debug", False)
        if not isinstance(debug_enabled, bool):
            raise ValueError("'interaction.debug' must be a boolean")
        interaction = {
            "keyboard": normalized_keyboard,
            "user_actions": normalized_user_actions,
        }
        if debug_enabled:
            interaction["debug"] = True

    if not field_names:
        raise ValueError("At least one component is required")
    return (
        field_names,
        normalized_sides["front"],
        normalized_sides["back"],
        header,
        interaction,
    )
