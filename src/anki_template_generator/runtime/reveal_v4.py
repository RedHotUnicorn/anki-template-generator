"""Asset loading for the Component Mode v4 Reveal runtime."""
from importlib.resources import files


def load_component_v4_reveal_runtime():
    """Load Reveal after the shared v4 List parser; no attempt store is needed."""
    package = files("anki_template_generator")
    assets = (
        package.joinpath("assets", "runtime", "table_tokenizer.js"),
        package.joinpath("assets", "runtime", "content_v4.js"),
        package.joinpath("assets", "runtime", "reveal_v4.js"),
    )
    return "\n".join(asset.read_bytes().decode("utf-8") for asset in assets)
