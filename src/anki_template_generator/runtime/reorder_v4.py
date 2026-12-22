"""Asset loading for the Component Mode v4 Reorder runtime."""
from importlib.resources import files


def load_component_v4_reorder_runtime():
    """Load Reorder with its low-level v4 parsing and persistence dependencies."""
    package = files("anki_template_generator")
    assets = (
        package.joinpath("assets", "runtime", "table_tokenizer.js"),
        package.joinpath("assets", "runtime", "attempt_persistence.js"),
        package.joinpath("assets", "runtime", "content_v4.js"),
        package.joinpath("assets", "runtime", "reorder_v4.js"),
    )
    return "\n".join(asset.read_bytes().decode("utf-8") for asset in assets)
