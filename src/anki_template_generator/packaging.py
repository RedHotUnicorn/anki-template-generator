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


def write_combined_stylesheet(output_directories, output_root):
    """Combine the stylesheets from successful batch outputs into one root file."""
    output_root = Path(output_root)
    sections = []
    directories = [Path(directory) for directory in output_directories]
    for output_dir in directories:
        stylesheet_path = output_dir / "styling.css"
        stylesheet = stylesheet_path.read_text(encoding="utf-8").strip()
        label = output_dir.relative_to(output_root).as_posix()
        sections.append(
            "/* ATG template stylesheet: {} */\n{}".format(label, stylesheet)
        )

    combined_path = output_root / "combined.css"
    if not sections:
        combined_path.unlink(missing_ok=True)
        return None

    output_root.mkdir(parents=True, exist_ok=True)
    combined_path.write_text(
        "\n\n".join(sections) + "\n", encoding="utf-8", newline=""
    )

    batch_note = (
        "[ATG batch CSS instructions]\n"
        "Batch generation note:\n"
        "- The batch output root also contains combined.css, which concatenates the "
        "styling.css files from successful bundles in deterministic order.\n"
        "- When several generated Card Types share one Anki note type, paste combined.css "
        "into that note type's shared Styling field once instead of appending each "
        "per-template stylesheet.\n"
        "- The individual styling.css remains available for single-template installs "
        "or when templates use different note types.\n"
        "- Custom HTML CSS is copied as authored; namespace its selectors to prevent "
        "unintended effects on other card templates.\n"
        "[/ATG batch CSS instructions]\n"
    )
    for output_dir in directories:
        install_path = output_dir / "INSTALL.txt"
        if not install_path.is_file():
            continue
        install_text = install_path.read_text(encoding="utf-8")
        if "Batch generation note:" not in install_text:
            install_path.write_text(
                install_text.rstrip() + "\n\n" + batch_note,
                encoding="utf-8",
                newline="",
            )
    return combined_path


def remove_combined_stylesheet(output_directories, output_root):
    """Remove a previously generated batch stylesheet and its install note."""
    output_root = Path(output_root)
    (output_root / "combined.css").unlink(missing_ok=True)
    for output_dir in output_directories:
        install_path = Path(output_dir) / "INSTALL.txt"
        if not install_path.is_file():
            continue
        install_text = install_path.read_text(encoding="utf-8")
        start = install_text.find("[ATG batch CSS instructions]")
        if start < 0:
            continue
        end_marker = "[/ATG batch CSS instructions]"
        end = install_text.find(end_marker, start)
        if end < 0:
            continue
        end += len(end_marker)
        cleaned = install_text[:start].rstrip() + install_text[end:]
        install_path.write_text(cleaned.rstrip() + "\n", encoding="utf-8", newline="")
