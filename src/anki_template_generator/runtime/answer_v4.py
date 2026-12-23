"""Asset loading for the Component Mode v4 Answer runtime."""
from importlib.resources import files


def load_component_v4_answer_runtime():
    """Load Answer with the shared List parser and guarded attempt persistence."""
    package = files("anki_template_generator")
    assets = (
        package.joinpath("assets", "runtime", "attempt_persistence.js"),
        package.joinpath("assets", "runtime", "content_v4.js"),
        package.joinpath("assets", "runtime", "answer_v4.js"),
    )
    return "\n".join(asset.read_bytes().decode("utf-8") for asset in assets)
