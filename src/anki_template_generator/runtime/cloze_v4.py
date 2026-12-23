"""Asset loading for Component Mode v4 Randomized Cloze."""
from importlib.resources import files


def load_component_v4_randomized_cloze_runtime():
    """Load shared List parsing, attempt persistence, and Randomized Cloze selector."""
    package = files("anki_template_generator")
    assets = (
        package.joinpath("assets", "runtime", "table_tokenizer.js"),
        package.joinpath("assets", "runtime", "attempt_persistence.js"),
        package.joinpath("assets", "runtime", "content_v4.js"),
        package.joinpath("assets", "runtime", "randomized_cloze_v4.js"),
    )
    return "\n".join(asset.read_bytes().decode("utf-8") for asset in assets)
