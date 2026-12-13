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
    javascript_path = output_dir / "javascript.js"
    if javascript is not None:
        javascript_path.write_text(javascript, encoding="utf-8", newline="")
    else:
        javascript_path.unlink(missing_ok=True)
    (output_dir / "INSTALL.txt").write_text(
        install_text, encoding="utf-8", newline=""
    )
    return output_dir
