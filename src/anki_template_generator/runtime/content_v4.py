"""Asset loading for the Component Mode v4 Content runtime."""

from importlib.resources import files


def load_component_v4_content_runtime():
    """Return the standalone v4 Content runtime with its Table tokenizer.

    Kept separate from the v3 runtime bundle so introducing v4 does not alter
    the JavaScript assembled for existing Component Mode or Custom HTML cards.
    """
    package = files("anki_template_generator")
    assets = (
        package.joinpath("assets", "runtime", "table_tokenizer.js"),
        package.joinpath("assets", "runtime", "content_v4.js"),
    )
    return "\n".join(asset.read_bytes().decode("utf-8") for asset in assets)
