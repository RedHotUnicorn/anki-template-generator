"""Write generated template files without owning template semantics."""

from pathlib import Path


def write_template_files(
    output_root,
    template_name,
    front,
    back,
    styling,
    javascript,
    install_text,
):
    """Write a bundle in the established file sequence and return its path."""
    output_dir = Path(output_root) / template_name
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "front.html").write_text(front, encoding="utf-8", newline="")
    (output_dir / "back.html").write_text(back, encoding="utf-8", newline="")
    (output_dir / "styling.css").write_text(styling, encoding="utf-8", newline="")
    if javascript is not None:
        (output_dir / "javascript.js").write_text(
            javascript, encoding="utf-8", newline=""
        )
    (output_dir / "INSTALL.txt").write_text(
        install_text, encoding="utf-8", newline=""
    )
    return output_dir
