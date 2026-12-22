"""Asset loading for the Component Mode v4 Relation runtime."""

from importlib.resources import files


def load_component_v4_relation_runtime():
    """Return the standalone v4 Relation runtime and its parsing dependencies.

    This bundle stays separate from the legacy v3 Activity runtime. Relation
    reuses the shared attempt-persistence helper and the v4 Table/Content parsers.
    """
    package = files("anki_template_generator")
    assets = (
        package.joinpath("assets", "runtime", "table_tokenizer.js"),
        package.joinpath("assets", "runtime", "attempt_persistence.js"),
        package.joinpath("assets", "runtime", "content_v4.js"),
        package.joinpath("assets", "runtime", "relation_v4.js"),
    )
    return "\n".join(asset.read_bytes().decode("utf-8") for asset in assets)
