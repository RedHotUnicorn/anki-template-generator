# Theme Preview Lab

Theme Preview Lab is a development-only visual review tool. It generates normal Anki bundles through the existing Python generator, substitutes fixture values for Anki fields, and renders the generated Front/Back HTML and CSS in Chromium through Playwright.

It does not add a runtime dependency, connect to Anki, open Anki, or touch a collection.

## Setup

Use a separate virtual environment for the preview tool:

    python3 -m venv .venv-preview
    source .venv-preview/bin/activate
    python -m pip install -r requirements-preview.txt
    python -m playwright install chromium

On Linux, if Playwright reports missing system libraries, install them with:

    python -m playwright install-deps chromium

## Run

From the repository root:

    python3 scripts/theme_preview.py

The default manifest is `preview/theme-preview.json`. It is kept outside `examples/` because `generate-all` treats every JSON file below its source directory as a generator configuration. Config paths in the manifest are relative to the repository root. To use another fixture matrix:

    python3 scripts/theme_preview.py --manifest path/to/preview.json --output .preview-lab

Open .preview-lab/index.html in a browser. The output contains:

- screenshots/ — full-page PNG captures for each selected case, side, viewport and mode.
- visual-diffs/ — highlighted difference images for failed screenshot comparisons.
- html/ — the exact rendered preview documents used to produce the captures.
- index.html — a browsable screenshot gallery.
- layout-report.json — computed card/component geometry and key typography values.
- diagnostics.md — a compact text summary suitable for pasting into an issue or chat, including visual-regression results.

The default manifest marks the Editorial and Aubade Vocabulary cases for visual regression. It compares 16 variants (Front/Back, phone/desktop, Light/Night) against compact 48 × 48 sampled PNG baselines in `tests/visual_baselines/`. Full screenshot dimensions must match; a run fails when more than 0.1% of sampled pixels differ by more than 20 RGB levels. This sampled comparison is a fast regression signal, not a pixel-perfect substitute for reviewing the full-resolution gallery. To intentionally regenerate baselines after reviewing the screenshots, run `python3 scripts/theme_preview.py --update-visual-baselines`; inspect every changed baseline before committing.

The manifest deliberately uses a curated matrix rather than generating every possible combination. Add cases for other Component Mode examples or alternate data conditions; use the per-case sides, modes, and viewports keys to keep the matrix focused. Cases can also declare `layout_assertions`; these are evaluated against Chromium's measured geometry and fail the preview run when a required layout condition is not met. The generic Term regression case checks a minimum text-width ratio and rejects nested vertical scrollbars at a compact 651 × 673 viewport. A case may load its Anki field strings from a repository-relative `fields_file` JSON sidecar; inline `fields` values override matching sidecar keys.

## Rendering boundary

The tool uses the generator's actual front.html, back.html, and styling.css; it does not recreate component markup or theme CSS. Its small Anki template adapter supports nested field guards, inverted guards, `text:` fields, `cloze:` fields, and FrontSide. Cloze rendering is an intentionally limited approximation of the first generated card for the basic `{{cN::text}}` and `{{cN::text::hint}}` forms; it is not a complete implementation of Anki's template engine or nested/newer cloze syntax. It currently targets Component Mode rather than arbitrary Custom HTML templates.

Chromium is a repeatable browser renderer, not a byte-for-byte substitute for Anki Desktop or mobile WebViews. The preview shell includes the known Anki Desktop global button margin, but client/version differences can remain. Treat the gallery and computed-style report as fast design feedback; final client acceptance still belongs in Anki.

PNG is the primary visual output. Raw HTML-to-SVG approaches generally package HTML through foreignObject and are not a more faithful representation of browser layout. The JSON/Markdown reports provide compact text diagnostics.

