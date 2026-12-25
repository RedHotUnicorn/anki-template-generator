#!/usr/bin/env python3
"""Render generated Anki templates in Chromium for fast theme inspection."""
from __future__ import annotations

import argparse
import asyncio
import base64
import html
import json
import re
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from anki_template_generator.cli import generate_config  # noqa: E402


_TOKEN_RE = re.compile(
    r"{{\s*(?:(?P<marker>[#^/])\s*(?P<condition>[^{}]+?)"
    r"|(?:(?P<filter>text|cloze):\s*)?(?P<field>[^{}]+?))\s*}}"
)
_CLOZE_RE = re.compile(
    r"{{c(?P<ordinal>[1-9][0-9]*)::(?P<text>.*?)(?:::(?P<hint>.*?))?}}",
    re.DOTALL,
)
_PREVIEW_CLOZE_ORDINAL = 1
_SPECIAL_FIELDS = {
    "Card": "Preview",
    "CardID": "Preview",
    "Type": "Basic",
    "Tags": "",
    "Deck": "",
    "Subdeck": "",
}


class _TextExtractor(HTMLParser):
    """Extract visible text for Anki's text field filter."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def _plain_text(value: str) -> str:
    parser = _TextExtractor()
    parser.feed(value)
    parser.close()
    return "".join(parser.parts)


def _field_value(
    field_name: str,
    fields: dict[str, str],
    front_side: str,
) -> str:
    if field_name == "FrontSide":
        return front_side
    if field_name in _SPECIAL_FIELDS:
        return _SPECIAL_FIELDS[field_name]
    return fields.get(field_name, "")


def _render_cloze_field(value: str, side: str) -> str:
    """Approximate Anki's cloze filter for the first generated cloze card."""
    def replace(match: re.Match[str]) -> str:
        ordinal = int(match.group("ordinal"))
        text = match.group("text")
        hint = match.group("hint")
        if side == "front" and ordinal == _PREVIEW_CLOZE_ORDINAL:
            label = hint if hint is not None else "..."
            return '<span class="cloze">[{}]</span>'.format(label)
        if side == "back":
            return '<span class="cloze">{}</span>'.format(text)
        return text

    return _CLOZE_RE.sub(replace, value)


def _render_region(
    template: str,
    fields: dict[str, str],
    front_side: str,
    side: str,
    start: int = 0,
    closing_field: str | None = None,
) -> tuple[str, int]:
    """Render a nested subset of Anki fields and conditional sections."""
    output: list[str] = []
    position = start

    while True:
        match = _TOKEN_RE.search(template, position)
        if match is None:
            output.append(template[position:])
            if closing_field is not None:
                raise ValueError(
                    "Unclosed Anki conditional for field '{}'".format(closing_field)
                )
            return "".join(output), len(template)

        output.append(template[position:match.start()])
        marker = match.group("marker")

        if marker == "/":
            field_name = (match.group("condition") or "").strip()
            if closing_field is None or field_name != closing_field:
                raise ValueError(
                    "Unexpected closing Anki conditional for field '{}'".format(
                        field_name
                    )
                )
            return "".join(output), match.end()

        if marker in ("#", "^"):
            field_name = (match.group("condition") or "").strip()
            inner, next_position = _render_region(
                template,
                fields,
                front_side,
                side,
                match.end(),
                closing_field=field_name,
            )
            present = bool(_field_value(field_name, fields, front_side).strip())
            if (marker == "#" and present) or (marker == "^" and not present):
                output.append(inner)
            position = next_position
            continue

        field_name = (match.group("field") or "").strip()
        value = _field_value(field_name, fields, front_side)
        if match.group("filter") == "text":
            value = html.escape(_plain_text(value), quote=False)
        elif match.group("filter") == "cloze":
            value = _render_cloze_field(value, side)
        output.append(value)
        position = match.end()


def render_anki_template(
    template: str,
    fields: dict[str, str],
    *,
    front_side: str = "",
    side: str = "front",
) -> str:
    """Substitute fields; cloze previews model the first card only."""
    if side not in {"front", "back"}:
        raise ValueError("Preview side must be 'front' or 'back'.")
    rendered, _ = _render_region(template, fields, front_side, side)
    return rendered


def _load_bundle(config_path: Path, theme_id: str = "editorial") -> dict[str, str]:
    """Generate a real bundle and keep its HTML/CSS in memory."""
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if config.get("mode") == "custom_html":
        raise ValueError(
            "Theme Preview Lab currently supports Component Mode templates only: "
            + str(config_path.relative_to(ROOT))
        )

    with tempfile.TemporaryDirectory(prefix="atg-theme-preview-") as directory:
        output_dir, _ = generate_config(config_path, Path(directory), theme_id=theme_id)
        bundle = {
            "front": (output_dir / "front.html").read_text(encoding="utf-8"),
            "back": (output_dir / "back.html").read_text(encoding="utf-8"),
            "css": (output_dir / "styling.css").read_text(encoding="utf-8"),
            "name": config["name"],
        }
    return bundle


def _load_manifest(path: Path) -> list[dict[str, Any]]:
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(
            "Cannot read preview manifest {}: {}".format(path, error)
        ) from error

    defaults = manifest.get("defaults", {})
    cases = manifest.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError("Preview manifest must contain a non-empty 'cases' array")

    normalized_cases: list[dict[str, Any]] = []
    for index, case in enumerate(cases, start=1):
        if not isinstance(case, dict):
            raise ValueError("Case {} must be an object".format(index))

        name = case.get("name")
        config_value = case.get("config")
        theme_id = case.get("theme", "editorial")
        fields = case.get("fields", {})
        fields_file_value = case.get("fields_file")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Case {} needs a non-empty name".format(index))
        if not isinstance(config_value, str) or not config_value.strip():
            raise ValueError("Case '{}' needs a config path".format(name))
        if not isinstance(theme_id, str) or not re.fullmatch(r"[a-z][a-z0-9_-]*", theme_id):
            raise ValueError("Invalid theme ID for case {}".format(name))
        if not isinstance(fields, dict) or any(
            not isinstance(value, str) for value in fields.values()
        ):
            raise ValueError("Case '{}' fields must map names to strings".format(name))
        visual_regression = case.get("visual_regression", False)
        if not isinstance(visual_regression, bool):
            raise ValueError("Case '{}' visual_regression must be a boolean".format(name))

        if fields_file_value is not None:
            if not isinstance(fields_file_value, str) or not fields_file_value.strip():
                raise ValueError("Case '{}' fields_file must be a non-empty path".format(name))
            fields_file_path = (ROOT / fields_file_value).resolve()
            if ROOT not in fields_file_path.parents or not fields_file_path.is_file():
                raise ValueError(
                    "Case '{}' fields_file must be an existing file inside the repository: {}".format(
                        name, fields_file_value
                    )
                )
            try:
                fixture_fields = json.loads(fields_file_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as error:
                raise ValueError(
                    "Cannot read fields_file for case '{}': {}".format(name, error)
                ) from error
            if not isinstance(fixture_fields, dict) or any(
                not isinstance(value, str) for value in fixture_fields.values()
            ):
                raise ValueError(
                    "Case '{}' fields_file must contain a JSON object of string values".format(name)
                )
            fields = {**fixture_fields, **fields}

        config_path = (ROOT / config_value).resolve()
        if ROOT not in config_path.parents or not config_path.is_file():
            raise ValueError(
                "Case '{}' config must be an existing file inside the repository: {}".format(
                    name, config_value
                )
            )

        sides = case.get("sides", defaults.get("sides", ["front", "back"]))
        modes = case.get("modes", defaults.get("modes", ["light", "night"]))
        viewports = case.get("viewports", defaults.get("viewports", []))
        layout_assertions = case.get("layout_assertions", {})
        if not isinstance(layout_assertions, dict):
            raise ValueError("Case '{}' layout_assertions must be an object".format(name))
        unknown_assertions = set(layout_assertions) - {
            "card_min_width_ratio",
            "term_min_width_ratio",
            "term_no_internal_scroll",
            "content_min_width_ratio",
            "content_no_internal_vertical_scroll",
        }
        if unknown_assertions:
            raise ValueError(
                "Case '{}' has unsupported layout assertions: {}".format(
                    name, ", ".join(sorted(unknown_assertions))
                )
            )
        for assertion_name in (
            "card_min_width_ratio",
            "term_min_width_ratio",
            "content_min_width_ratio",
        ):
            if assertion_name not in layout_assertions:
                continue
            ratio = layout_assertions[assertion_name]
            if (
                isinstance(ratio, bool)
                or not isinstance(ratio, (int, float))
                or not 0 < ratio <= 1
            ):
                raise ValueError(
                    "Case '{}' {} must be a number in (0, 1]".format(
                        name, assertion_name
                    )
                )
        for assertion_name in (
            "term_no_internal_scroll",
            "content_no_internal_vertical_scroll",
        ):
            if assertion_name in layout_assertions and not isinstance(
                layout_assertions[assertion_name], bool
            ):
                raise ValueError(
                    "Case '{}' {} must be a boolean".format(name, assertion_name)
                )
        if not isinstance(sides, list) or not sides or any(
            side not in ("front", "back") for side in sides
        ):
            raise ValueError(
                "Case '{}' sides must contain front and/or back".format(name)
            )
        if not isinstance(modes, list) or not modes or any(
            mode not in ("light", "night") for mode in modes
        ):
            raise ValueError(
                "Case '{}' modes must contain light and/or night".format(name)
            )
        if not isinstance(viewports, list) or not viewports:
            raise ValueError("Case '{}' needs at least one viewport".format(name))

        for viewport in viewports:
            if (
                not isinstance(viewport, dict)
                or not isinstance(viewport.get("name"), str)
                or not isinstance(viewport.get("width"), int)
                or not isinstance(viewport.get("height"), int)
                or viewport["width"] < 1
                or viewport["height"] < 1
            ):
                raise ValueError(
                    "Case '{}' has an invalid viewport; provide name, positive width and height".format(
                        name
                    )
                )

        normalized_cases.append(
            {
                **case,
                "name": name.strip(),
                "config_path": config_path,
                "theme": theme_id,
                "fields": fields,
                "visual_regression": visual_regression,
                "sides": sides,
                "modes": modes,
                "viewports": viewports,
            }
        )

    return normalized_cases


def _slug(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "preview"


def _visual_baseline_path(slug: str) -> Path:
    return ROOT / "tests" / "visual_baselines" / (slug + ".json")


_VISUAL_COMPARE_SCRIPT = r"""async ({ current, baselinePng, channelThreshold }) => {
  const load = (source) => new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => resolve(image);
    image.onerror = reject;
    image.src = source;
  });
  const currentImage = await load(`data:image/png;base64,${current}`);
  const gridWidth = 48;
  const gridHeight = 48;
  const grid = document.createElement('canvas');
  grid.width = gridWidth;
  grid.height = gridHeight;
  const gridContext = grid.getContext('2d', { willReadFrequently: true });
  gridContext.drawImage(currentImage, 0, 0, gridWidth, gridHeight);
  if (!baselinePng) {
    return {
      sourceWidth: currentImage.width,
      sourceHeight: currentImage.height,
      gridWidth,
      gridHeight,
      baselinePng: grid.toDataURL('image/png').split(',')[1]
    };
  }
  const baselineImage = await load(`data:image/png;base64,${baselinePng}`);
  if (baselineImage.width !== gridWidth || baselineImage.height !== gridHeight) {
    throw new Error('Visual baseline has unexpected dimensions.');
  }
  gridContext.clearRect(0, 0, gridWidth, gridHeight);
  gridContext.drawImage(currentImage, 0, 0, gridWidth, gridHeight);
  const currentPixels = gridContext.getImageData(0, 0, gridWidth, gridHeight);
  const baselineCanvas = document.createElement('canvas');
  baselineCanvas.width = gridWidth;
  baselineCanvas.height = gridHeight;
  const baselineContext = baselineCanvas.getContext('2d');
  baselineContext.drawImage(baselineImage, 0, 0);
  const baselinePixels = baselineContext.getImageData(0, 0, gridWidth, gridHeight);
  const diff = gridContext.createImageData(gridWidth, gridHeight);
  let changedPixels = 0;
  for (let index = 0; index < currentPixels.data.length; index += 4) {
    const delta = Math.max(
      Math.abs(currentPixels.data[index] - baselinePixels.data[index]),
      Math.abs(currentPixels.data[index + 1] - baselinePixels.data[index + 1]),
      Math.abs(currentPixels.data[index + 2] - baselinePixels.data[index + 2])
    );
    if (delta > channelThreshold) {
      changedPixels += 1;
      diff.data[index] = 255;
      diff.data[index + 1] = 0;
      diff.data[index + 2] = 170;
      diff.data[index + 3] = 255;
    } else {
      diff.data[index + 3] = 0;
    }
  }
  gridContext.putImageData(diff, 0, 0);
  const diffCanvas = document.createElement('canvas');
  diffCanvas.width = currentImage.width;
  diffCanvas.height = currentImage.height;
  const diffContext = diffCanvas.getContext('2d');
  diffContext.imageSmoothingEnabled = false;
  diffContext.drawImage(grid, 0, 0, diffCanvas.width, diffCanvas.height);
  return {
    sourceWidth: currentImage.width,
    sourceHeight: currentImage.height,
    gridWidth,
    gridHeight,
    changedPixels,
    totalPixels: gridWidth * gridHeight,
    diffRatio: changedPixels / (gridWidth * gridHeight),
    diffDataUrl: diffCanvas.toDataURL('image/png')
  };
}""";


async def _compare_screenshot(
    page: Any,
    current_png: bytes,
    baseline_png_base64: str | None,
    *,
    channel_threshold: int = 20,
) -> dict[str, Any]:
    result = await page.evaluate(
        _VISUAL_COMPARE_SCRIPT,
        {
            "current": base64.b64encode(current_png).decode("ascii"),
            "baselinePng": baseline_png_base64,
            "channelThreshold": channel_threshold,
        },
    )
    if result.get("diffDataUrl"):
        result["diff_png"] = base64.b64decode(result.pop("diffDataUrl").split(",", 1)[1])
    else:
        result["diff_png"] = None
    return result


def _build_document(
    rendered_markup: str,
    stylesheet: str,
    *,
    title: str,
    mode: str,
) -> str:
    body_class = "nightMode" if mode == "night" else ""
    shell_css = """
html, body {
  min-height: 100%;
  margin: 0;
  padding: 0;
}
body {
  background: #ffffff;
  color: #202b33;
}
body.nightMode {
  background: #1d272c;
  color: #e7ecec;
}
.card {
  box-sizing: border-box;
  min-height: 100vh;
  font-family: Arial, Helvetica, sans-serif;
  font-size: 20px;
  text-align: center;
  color: inherit;
}
/* Anki Desktop's reviewer stylesheet applies this global button margin. */
button {
  margin: 1em 0.5em;
}
"""
    return (
        "<!doctype html><html><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        "<title>{}</title><style>{}\n{}</style></head>"
        "<body class=\"{}\"><div class=\"card\">{}</div></body></html>"
    ).format(
        html.escape(title),
        shell_css,
        stylesheet,
        body_class,
        rendered_markup,
    )


_LAYOUT_SCRIPT = r"""() => {
  const box = (element) => {
    if (!element) return null;
    const rect = element.getBoundingClientRect();
    return {
      x: Math.round(rect.x * 10) / 10,
      y: Math.round(rect.y * 10) / 10,
      width: Math.round(rect.width * 10) / 10,
      height: Math.round(rect.height * 10) / 10
    };
  };
  const styles = (element) => {
    if (!element) return null;
    const css = getComputedStyle(element);
    return {
      display: css.display,
      fontFamily: css.fontFamily,
      fontSize: css.fontSize,
      lineHeight: css.lineHeight,
      maxWidth: css.maxWidth,
      marginTop: css.marginTop,
      marginBottom: css.marginBottom,
      paddingTop: css.paddingTop,
      paddingBottom: css.paddingBottom,
      backgroundColor: css.backgroundColor,
      borderTopColor: css.borderTopColor,
      borderTopWidth: css.borderTopWidth,
      borderBottomWidth: css.borderBottomWidth
    };
  };
  const root = document.querySelector(".anki-component-card");
  const rootCss = root ? getComputedStyle(root) : null;
  const rootUsableWidth = root && rootCss
    ? root.clientWidth -
      parseFloat(rootCss.paddingLeft) -
      parseFloat(rootCss.paddingRight)
    : null;
  const term = root && root.querySelector(".anki-component--term h1");
  const termCss = styles(term);
  const rootRect = root ? root.getBoundingClientRect() : null;
  const termRect = term ? term.getBoundingClientRect() : null;
  const termComponent = term && term.closest(".anki-component--term");
  const termComponentCss = styles(termComponent);
  const hasInternalVerticalScroll = (element) => {
    if (!element) return false;
    const overflowY = getComputedStyle(element).overflowY;
    const scrollable = ["auto", "scroll", "overlay"].indexOf(overflowY) !== -1;
    return scrollable && element.scrollHeight > element.clientHeight + 1;
  };
  const components = root
    ? Array.from(root.querySelectorAll(".anki-component")).map((element) => {
        const heading = element.querySelector(".anki-component__title");
        return {
          type: element.dataset.atgComponentType || "",
          field: element.dataset.atgField || "",
          active: element.dataset.atgActiveSection === "true",
          heading: heading ? heading.innerText : "",
          box: box(element),
          style: styles(element)
        };
      })
    : [];
  const v4Content = root
    ? Array.from(root.querySelectorAll(".atg-v4-content")).map((element) => {
        const rect = element.getBoundingClientRect();
        const body = element.querySelector(".atg-v4-content__body");
        const label = element.querySelector(".atg-v4-content__label");
        const roleClass = Array.from(element.classList).find((name) =>
          name.indexOf("atg-v4-content--") === 0
        );
        return {
          role: roleClass ? roleClass.replace("atg-v4-content--", "") : "",
          label: label ? label.innerText : "",
          box: box(element),
          widthRatio: rootUsableWidth > 0
            ? Math.round((rect.width / rootUsableWidth) * 1000) / 1000
            : null,
          bodyFontFamily: body ? getComputedStyle(body).fontFamily : null,
          bodyFontSize: body ? getComputedStyle(body).fontSize : null,
          hasInternalVerticalScroll:
            hasInternalVerticalScroll(element) || hasInternalVerticalScroll(body)
        };
      })
    : [];
  return {
    viewport: { width: window.innerWidth, height: window.innerHeight },
    document: {
      width: document.documentElement.scrollWidth,
      height: document.documentElement.scrollHeight,
      horizontalOverflow: document.documentElement.scrollWidth > window.innerWidth + 1
    },
    card: root ? {
      ...box(root),
      viewportWidthRatio: Math.round((rootRect.width / window.innerWidth) * 1000) / 1000
    } : null,
    term: term ? {
      text: term.innerText,
      box: box(term),
      usableWidth: Math.round(rootUsableWidth * 10) / 10,
      widthRatio: rootUsableWidth > 0
        ? Math.round((termRect.width / rootUsableWidth) * 1000) / 1000
        : null,
      fontFamily: termCss.fontFamily,
      fontSize: termCss.fontSize,
      lineHeight: termCss.lineHeight,
      maxWidth: termCss.maxWidth,
      componentBox: box(termComponent),
      componentOverflowY: termComponentCss.overflowY,
      componentScrollHeight: termComponent ? termComponent.scrollHeight : null,
      componentClientHeight: termComponent ? termComponent.clientHeight : null,
      hasInternalVerticalScroll:
        hasInternalVerticalScroll(root) ||
        hasInternalVerticalScroll(termComponent)
    } : null,
    components,
    v4Content
  };
}"""


def _validate_layout_assertions(
    case: dict[str, Any],
    layout: dict[str, Any],
    side: str,
    viewport: dict[str, Any],
) -> None:
    """Fail Preview when a case's explicit layout expectations are not met."""
    assertions = case.get("layout_assertions", {})
    minimum_card_ratio = assertions.get("card_min_width_ratio")
    minimum_term_ratio = assertions.get("term_min_width_ratio")
    require_no_internal_scroll = assertions.get("term_no_internal_scroll", False)
    minimum_content_ratio = assertions.get("content_min_width_ratio")
    require_no_content_scroll = assertions.get(
        "content_no_internal_vertical_scroll", False
    )
    if (
        minimum_card_ratio is None
        and minimum_term_ratio is None
        and not require_no_internal_scroll
        and minimum_content_ratio is None
        and not require_no_content_scroll
    ):
        return

    card = layout.get("card")
    if minimum_card_ratio is not None:
        if not isinstance(card, dict) or not isinstance(
            card.get("viewportWidthRatio"), (int, float)
        ):
            raise ValueError(
                "Preview layout assertion failed for '{}': Card container is missing "
                "on {} at {}.".format(case["name"], side, viewport["name"])
            )
        actual_card_ratio = card["viewportWidthRatio"]
        if actual_card_ratio < minimum_card_ratio:
            raise ValueError(
                "Preview layout assertion failed for '{}': Card container uses {:.1%} "
                "of the viewport width on {} at {}; expected at least {:.1%}.".format(
                    case["name"], actual_card_ratio, side, viewport["name"],
                    minimum_card_ratio
                )
            )

    term = layout.get("term")
    if minimum_term_ratio is not None or require_no_internal_scroll:
        if not isinstance(term, dict) or not isinstance(
            term.get("widthRatio"), (int, float)
        ):
            raise ValueError(
                "Preview layout assertion failed for '{}': Term heading is missing "
                "on {} at {}.".format(case["name"], side, viewport["name"])
            )

    if minimum_term_ratio is not None:
        actual_ratio = term["widthRatio"]
        if actual_ratio < minimum_term_ratio:
            raise ValueError(
                "Preview layout assertion failed for '{}': Term heading uses {:.1%} "
                "of the card's content width on {} at {}; expected at least {:.1%}.".format(
                    case["name"], actual_ratio, side, viewport["name"], minimum_term_ratio
                )
            )

    if require_no_internal_scroll and term.get("hasInternalVerticalScroll"):
        raise ValueError(
            "Preview layout assertion failed for '{}': Term/card has an internal "
            "vertical scrollbar on {} at {}.".format(
                case["name"], side, viewport["name"]
            )
        )

    content = layout.get("v4Content")
    if minimum_content_ratio is not None or require_no_content_scroll:
        if not isinstance(content, list) or not content:
            raise ValueError(
                "Preview layout assertion failed for '{}': v4 Content sections are "
                "missing on {} at {}.".format(case["name"], side, viewport["name"])
            )

    if minimum_content_ratio is not None:
        for section in content:
            actual_ratio = section.get("widthRatio")
            if not isinstance(actual_ratio, (int, float)):
                raise ValueError(
                    "Preview layout assertion failed for '{}': Content role '{}' "
                    "has no measurable width on {} at {}.".format(
                        case["name"], section.get("role", "unknown"),
                        side, viewport["name"]
                    )
                )
            if actual_ratio < minimum_content_ratio:
                raise ValueError(
                    "Preview layout assertion failed for '{}': Content role '{}' "
                    "uses {:.1%} of the card's content width on {} at {}; expected "
                    "at least {:.1%}.".format(
                        case["name"], section.get("role", "unknown"), actual_ratio,
                        side, viewport["name"], minimum_content_ratio
                    )
                )

    if require_no_content_scroll:
        for section in content:
            if section.get("hasInternalVerticalScroll"):
                raise ValueError(
                    "Preview layout assertion failed for '{}': Content role '{}' "
                    "has an internal vertical scrollbar on {} at {}.".format(
                        case["name"], section.get("role", "unknown"),
                        side, viewport["name"]
                    )
                )


async def _render_variants(
    cases: list[dict[str, Any]],
    output_root: Path,
    *,
    update_visual_baselines: bool = False,
    max_diff_ratio: float = 0.001,
) -> list[dict[str, Any]]:
    try:
        from playwright.async_api import Error as PlaywrightError
        from playwright.async_api import async_playwright
    except ImportError as error:
        raise RuntimeError(
            "Playwright is not installed. Run: "
            "python3 -m pip install -r requirements-preview.txt"
        ) from error

    screenshots_dir = output_root / "screenshots"
    html_dir = output_root / "html"
    diff_dir = output_root / "visual-diffs"
    screenshots_dir.mkdir(parents=True, exist_ok=True)
    html_dir.mkdir(parents=True, exist_ok=True)

    reports: list[dict[str, Any]] = []
    bundle_cache: dict[tuple[Path, str], dict[str, str]] = {}
    seen_names: dict[str, int] = {}

    async with async_playwright() as playwright:
        try:
            browser = await playwright.chromium.launch(headless=True)
        except PlaywrightError as error:
            raise RuntimeError(
                "Chromium is not installed. Run: python3 -m playwright install chromium"
            ) from error

        try:
            for case in cases:
                config_path = case["config_path"]
                cache_key = (config_path, case["theme"])
                if cache_key not in bundle_cache:
                    bundle_cache[cache_key] = _load_bundle(config_path, case["theme"])
                bundle = bundle_cache[cache_key]
                fields = case["fields"]
                front_markup = render_anki_template(
                    bundle["front"], fields, side="front"
                )

                for side in case["sides"]:
                    source = bundle[side]
                    markup = (
                        front_markup
                        if side == "front"
                        else render_anki_template(
                            source, fields, front_side=front_markup, side="back"
                        )
                    )

                    for viewport in case["viewports"]:
                        for mode in case["modes"]:
                            base_slug = "{}-{}-{}-{}".format(
                                _slug(case["name"]),
                                side,
                                _slug(viewport["name"]),
                                mode,
                            )
                            seen_names[base_slug] = seen_names.get(base_slug, 0) + 1
                            slug = base_slug
                            if seen_names[base_slug] > 1:
                                slug += "-{}".format(seen_names[base_slug])

                            title = "{} / {} / {} / {}".format(
                                case["name"], side, viewport["name"], mode
                            )
                            document = _build_document(
                                markup,
                                bundle["css"],
                                title=title,
                                mode=mode,
                            )
                            html_path = html_dir / (slug + ".html")
                            screenshot_path = screenshots_dir / (slug + ".png")
                            html_path.write_text(document, encoding="utf-8")

                            page = await browser.new_page(
                                viewport={
                                    "width": viewport["width"],
                                    "height": viewport["height"],
                                },
                                device_scale_factor=1,
                            )
                            browser_errors: list[str] = []
                            page.on(
                                "pageerror",
                                lambda error, target=browser_errors: target.append(
                                    str(error)
                                ),
                            )
                            page.on(
                                "console",
                                lambda message, target=browser_errors: (
                                    target.append(message.text)
                                    if message.type == "error"
                                    else None
                                ),
                            )

                            async def serve_document(route: Any) -> None:
                                if route.request.is_navigation_request():
                                    await route.fulfill(
                                        status=200,
                                        content_type="text/html; charset=utf-8",
                                        body=document,
                                    )
                                else:
                                    await route.abort()

                            await page.route("**/*", serve_document)
                            try:
                                await page.goto(
                                    "http://127.0.0.1:8765/preview",
                                    wait_until="load",
                                )
                                await page.evaluate("document.fonts.ready")
                                await page.wait_for_timeout(250)
                                layout = await page.evaluate(_LAYOUT_SCRIPT)
                                _validate_layout_assertions(
                                    case, layout, side, viewport
                                )
                                screenshot_bytes = await page.screenshot(
                                    path=str(screenshot_path),
                                    full_page=True,
                                    animations="disabled",
                                )
                                visual_result = None
                                if case["visual_regression"]:
                                    baseline_path = _visual_baseline_path(slug)
                                    if update_visual_baselines:
                                        capture = await _compare_screenshot(
                                            page, screenshot_bytes, None
                                        )
                                        baseline_path.parent.mkdir(parents=True, exist_ok=True)
                                        baseline_path.write_text(
                                            json.dumps(
                                                {
                                                    "format": "atg-visual-grid-v1",
                                                    "source_width": capture["sourceWidth"],
                                                    "source_height": capture["sourceHeight"],
                                                    "grid_width": capture["gridWidth"],
                                                    "grid_height": capture["gridHeight"],
                                                    "png_base64": capture["baselinePng"],
                                                },
                                                indent=2,
                                            ) + "\n",
                                            encoding="utf-8",
                                        )
                                        visual_result = {
                                            "status": "baseline-updated",
                                            "baseline": baseline_path.relative_to(ROOT).as_posix(),
                                            "changed_pixels": 0,
                                            "total_pixels": capture["gridWidth"] * capture["gridHeight"],
                                            "diff_ratio": 0.0,
                                            "max_diff_ratio": max_diff_ratio,
                                        }
                                    else:
                                        if not baseline_path.is_file():
                                            raise ValueError(
                                                "Missing visual baseline '{}'. Run theme_preview.py "
                                                "--update-visual-baselines after reviewing the gallery.".format(
                                                    baseline_path.relative_to(ROOT)
                                                )
                                            )
                                        baseline_data = json.loads(
                                            baseline_path.read_text(encoding="utf-8")
                                        )
                                        if baseline_data.get("format") != "atg-visual-grid-v1":
                                            raise ValueError(
                                                "Unsupported visual baseline format in '{}'.".format(
                                                    baseline_path.relative_to(ROOT)
                                                )
                                            )
                                        comparison = await _compare_screenshot(
                                            page,
                                            screenshot_bytes,
                                            baseline_data.get("png_base64"),
                                        )
                                        dimensions_match = (
                                            baseline_data.get("source_width") == comparison["sourceWidth"]
                                            and baseline_data.get("source_height") == comparison["sourceHeight"]
                                        )
                                        passed = (
                                            dimensions_match
                                            and comparison["diffRatio"] <= max_diff_ratio
                                        )
                                        diff_path = None
                                        if not passed and comparison.get("diff_png"):
                                            diff_dir.mkdir(parents=True, exist_ok=True)
                                            diff_file = diff_dir / (slug + ".png")
                                            diff_file.write_bytes(comparison["diff_png"])
                                            diff_path = diff_file.relative_to(output_root).as_posix()
                                        visual_result = {
                                            "status": "passed" if passed else "failed",
                                            "baseline": baseline_path.relative_to(ROOT).as_posix(),
                                            "changed_pixels": comparison["changedPixels"],
                                            "total_pixels": comparison["totalPixels"],
                                            "diff_ratio": comparison["diffRatio"],
                                            "max_diff_ratio": max_diff_ratio,
                                            "source_size": [comparison["sourceWidth"], comparison["sourceHeight"]],
                                            "dimensions_match": dimensions_match,
                                            "grid_size": [comparison["gridWidth"], comparison["gridHeight"]],
                                            "diff_image": diff_path,
                                        }
                            finally:
                                await page.close()

                            reports.append(
                                {
                                    "case": case["name"],
                                    "template": bundle["name"],
                                    "side": side,
                                    "mode": mode,
                                    "viewport": viewport,
                                    "screenshot": str(
                                        screenshot_path.relative_to(output_root)
                                    ),
                                    "html": str(html_path.relative_to(output_root)),
                                    "layout": layout,
                                    "browser_errors": browser_errors,
                                    "visual_regression": visual_result,
                                }
                            )
        finally:
            await browser.close()

    return reports


def _write_gallery(output_root: Path, reports: list[dict[str, Any]]) -> None:
    cards = []
    for report in reports:
        title = "{} — {} — {} — {}".format(
            report["case"],
            report["side"].upper(),
            report["viewport"]["name"],
            report["mode"].upper(),
        )
        image_path = html.escape(report["screenshot"], quote=True)
        report_path = html.escape(report["html"], quote=True)
        layout = report["layout"]
        card_box = layout.get("card") or {}
        size = "{} × {}".format(
            round(card_box.get("width", 0)),
            round(card_box.get("height", 0)),
        )
        overflow = (
            "horizontal overflow"
            if layout.get("document", {}).get("horizontalOverflow")
            else "no horizontal overflow"
        )
        cards.append(
            '<article class="preview">'
            '<h2>{}</h2><p>{} · {}</p>'
            '<a href="{}"><img src="{}" alt="{}" loading="lazy"></a>'
            '<p class="meta">Card: {} · {}</p>'
            '<p><a href="{}">Rendered HTML</a></p>'
            "</article>".format(
                html.escape(title),
                html.escape(report["template"]),
                html.escape(report["case"]),
                image_path,
                image_path,
                html.escape(title),
                html.escape(size),
                html.escape(overflow),
                report_path,
            )
        )

    page = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Anki Theme Preview Lab</title>
<style>
  :root { color-scheme: light; font-family: Inter, ui-sans-serif, system-ui, sans-serif; }
  body { margin: 0; padding: 24px; color: #202b33; background: #f3f4f2; }
  header { max-width: 1200px; margin: 0 auto 24px; }
  h1 { margin: 0 0 8px; font-size: 28px; font-weight: 650; }
  header p { margin: 0; color: #65716c; }
  main { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 20px; max-width: 1600px; margin: auto; }
  .preview { min-width: 0; padding: 14px; border: 1px solid #dfe4e0; border-radius: 12px; background: #fff; }
  .preview h2 { margin: 0; font-size: 15px; line-height: 1.4; }
  .preview p { margin: 5px 0 10px; color: #66736d; font-size: 12px; }
  .preview img { display: block; width: 100%; height: auto; border: 1px solid #e4e6e3; background: #fff; }
  .preview .meta { margin-top: 8px; }
  a { color: #385e50; }
</style>
</head>
<body>
<header>
  <h1>Anki Theme Preview Lab</h1>
  <p>Generated templates rendered in Chromium. Open any image for its full-size screenshot.</p>
</header>
<main>
__CARDS__
</main>
</body>
</html>
"""
    (output_root / "index.html").write_text(
        page.replace("__CARDS__", "\n".join(cards)),
        encoding="utf-8",
    )
    (output_root / "layout-report.json").write_text(
        json.dumps(reports, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    lines = [
        "# Preview diagnostics",
        "",
        "Computed in Chromium from the generated Front/Back HTML and generated CSS.",
        "",
        "| Case | Side | Mode | Viewport | Card size | Term font | Term width | Internal scroll | Overflow | JS errors | Visual regression |",
        "| --- | --- | --- | --- | ---: | --- | ---: | --- | --- | ---: | --- |",
    ]
    for report in reports:
        layout = report["layout"]
        card = layout.get("card") or {}
        term = layout.get("term") or {}
        size = "{} × {}".format(
            round(card.get("width", 0)), round(card.get("height", 0))
        )
        term_font = term.get("fontSize", "—")
        term_width = (
            "{:.0%}".format(term["widthRatio"])
            if isinstance(term.get("widthRatio"), (int, float))
            else "—"
        )
        internal_scroll = (
            "yes" if term.get("hasInternalVerticalScroll") else "no"
        )
        overflow = (
            "yes" if layout.get("document", {}).get("horizontalOverflow") else "no"
        )
        visual = report.get("visual_regression")
        visual_status = "—"
        if visual:
            visual_status = "{} ({:.3%})".format(
                visual["status"], visual.get("diff_ratio", 0.0)
            )
        lines.append(
            "| {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
                report["case"].replace("|", "/"),
                report["side"],
                report["mode"],
                report["viewport"]["name"],
                size,
                term_font,
                term_width,
                internal_scroll,
                overflow,
                len(report["browser_errors"]),
                visual_status,
            )
        )
    (output_root / "diagnostics.md").write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Render generated Anki templates in Chromium and build a screenshot gallery."
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("preview/theme-preview.json"),
        help="JSON preview manifest; config paths inside it are relative to the repository root",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(".preview-lab"),
        help="output directory for screenshots, rendered HTML and reports",
    )
    parser.add_argument(
        "--update-visual-baselines",
        action="store_true",
        help="replace committed PNG baselines; review the gallery before committing",
    )
    args = parser.parse_args()

    manifest_path = args.manifest
    if not manifest_path.is_absolute():
        manifest_path = ROOT / manifest_path
    output_root = args.output
    if not output_root.is_absolute():
        output_root = ROOT / output_root

    try:
        cases = _load_manifest(manifest_path.resolve())
        output_root.mkdir(parents=True, exist_ok=True)
        reports = asyncio.run(
            _render_variants(
                cases,
                output_root,
                update_visual_baselines=args.update_visual_baselines,
            )
        )
        _write_gallery(output_root, reports)
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(1, "Error: {}\n".format(error))

    print("Rendered {} previews.".format(len(reports)))
    print("Gallery: {}".format(output_root / "index.html"))
    print("Diagnostics: {}".format(output_root / "diagnostics.md"))
    failures = [
        report for report in reports
        if (report.get("visual_regression") or {}).get("status") == "failed"
    ]
    if failures:
        print("Visual regression failed for {} preview(s):".format(len(failures)))
        for report in failures:
            visual = report["visual_regression"]
            print(
                "- {} / {} / {} / {}: {:.3%} pixels changed (limit {:.3%})".format(
                    report["case"], report["side"], report["mode"],
                    report["viewport"]["name"], visual["diff_ratio"],
                    visual["max_diff_ratio"],
                )
            )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
