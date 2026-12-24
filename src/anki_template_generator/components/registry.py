"""Static component metadata and renderer registry."""

from dataclasses import dataclass
from typing import Callable

from anki_template_generator.components.repeatable import (
    render_definition_list_component,
    render_example_list_component,
    render_mnemonic_component,
    render_collection_component,
)
from anki_template_generator.components.rich_content import render_rich_content_component
from anki_template_generator.components.answer_reveal import render_answer_reveal_component
from anki_template_generator.components.cloze import render_cloze_component
from anki_template_generator.components.regex_input import render_regex_input_component
from anki_template_generator.components.hint import render_hint_component
from anki_template_generator.components.term import render_term_component
from anki_template_generator.components.activity import (
    render_categorize_component,
    render_categorize_reveal_component,
)
from anki_template_generator.components.sequence import (
    render_sequence_component,
    render_sequence_reveal_component,
)


@dataclass(frozen=True)
class ComponentDefinition:
    identifier: str
    repeatable: bool
    allowed_options: frozenset[str]
    default_item_style: str | None
    renderer: Callable[..., str]
    requires_list_content: bool = False


_REPEATABLE_OPTIONS = frozenset(
    {"id", "limit", "overflow", "display", "item_style", "label", "show_label", "show_field_name", "order"}
)


_COLLECTION_OPTIONS = frozenset(
    {"id", "selection", "order", "display", "label", "show_label", "show_columns"}
)


COMPONENT_REGISTRY = {
    "term": ComponentDefinition(
        identifier="term",
        repeatable=False,
        allowed_options=frozenset({"appearance", "font_size", "label", "show_label"}),
        default_item_style=None,
        renderer=render_term_component,
    ),
    "rich_content": ComponentDefinition(
        identifier="rich_content",
        repeatable=False,
        allowed_options=frozenset({"label", "show_label", "show_field_name"}),
        default_item_style=None,
        renderer=render_rich_content_component,
    ),
    "hint": ComponentDefinition(
        identifier="hint",
        repeatable=False,
        allowed_options=frozenset({"placeholder", "behavior", "order"}),
        default_item_style=None,
        renderer=render_hint_component,
        requires_list_content=True,
    ),
    "cloze": ComponentDefinition(
        identifier="cloze",
        repeatable=False,
        allowed_options=frozenset(),
        default_item_style=None,
        renderer=render_cloze_component,
    ),
    "regex_input": ComponentDefinition(
        identifier="regex_input",
        repeatable=False,
        allowed_options=frozenset({"placeholder", "questions_field", "id", "label", "show_label"}),
        default_item_style=None,
        renderer=render_regex_input_component,
    ),
    "answer_reveal": ComponentDefinition(
        identifier="answer_reveal",
        repeatable=False,
        allowed_options=frozenset({"for", "label", "show_label"}),
        default_item_style=None,
        renderer=render_answer_reveal_component,
    ),
    "categorize": ComponentDefinition(
        identifier="categorize",
        repeatable=False,
        allowed_options=frozenset({
            "id", "facts_field", "source", "target", "direction", "selection"
        }),
        default_item_style=None,
        renderer=render_categorize_component,
    ),
    "categorize_reveal": ComponentDefinition(
        identifier="categorize_reveal",
        repeatable=False,
        allowed_options=frozenset({"for"}),
        default_item_style=None,
        renderer=render_categorize_reveal_component,
    ),
    "sequence": ComponentDefinition(
        identifier="sequence",
        repeatable=False,
        allowed_options=frozenset({"id", "position_column", "value_column"}),
        default_item_style=None,
        renderer=render_sequence_component,
    ),
    "sequence_reveal": ComponentDefinition(
        identifier="sequence_reveal",
        repeatable=False,
        allowed_options=frozenset({"for"}),
        default_item_style=None,
        renderer=render_sequence_reveal_component,
    ),
    "definition_list": ComponentDefinition(
        identifier="definition_list",
        repeatable=True,
        allowed_options=_REPEATABLE_OPTIONS,
        default_item_style="definition",
        renderer=render_definition_list_component,
    ),
    "example_list": ComponentDefinition(
        identifier="example_list",
        repeatable=True,
        allowed_options=_REPEATABLE_OPTIONS,
        default_item_style="example",
        renderer=render_example_list_component,
    ),
    "mnemonic": ComponentDefinition(
        identifier="mnemonic",
        repeatable=True,
        allowed_options=_REPEATABLE_OPTIONS,
        default_item_style="mnemonic",
        renderer=render_mnemonic_component,
    ),
    "collection": ComponentDefinition(
        identifier="collection",
        repeatable=True,
        allowed_options=_COLLECTION_OPTIONS,
        default_item_style="collection",
        renderer=render_collection_component,
    ),
}

COMPONENT_TYPES = frozenset(COMPONENT_REGISTRY)
COMPONENT_LIST_TYPES = frozenset(
    component_type
    for component_type, definition in COMPONENT_REGISTRY.items()
    if definition.repeatable
)
COMPONENT_RENDERERS = {
    component_type: definition.renderer
    for component_type, definition in COMPONENT_REGISTRY.items()
}



