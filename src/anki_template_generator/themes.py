"""Manifest-backed theme discovery and stylesheet assembly for Component Mode v4."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files
import json
from types import MappingProxyType
import re


_PACKAGE = "anki_template_generator"
_THEME_ID_RE = re.compile(r"^[a-z][a-z0-9_-]*$")
_FEATURE_ID_RE = re.compile(r"^[a-z][a-z0-9_-]*$")
_CSS_FILENAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\.css$")
_CARD_SCOPE_CLASS_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*$")
_CARD_SCOPE_TOKEN = "__ATG_CARD_SCOPE__"


class ThemeError(ValueError):
    """Raised when a theme manifest or stylesheet cannot be used."""


@dataclass(frozen=True)
class ThemeDefinition:
    """Validated, immutable metadata for one packaged theme."""

    id: str
    name: str
    description: str
    base_stylesheets: tuple[str, ...]
    feature_stylesheets: Mapping[str, tuple[str, ...]]


def available_themes() -> tuple[str, ...]:
    """Return packaged theme IDs that contain a theme manifest."""
    themes_root = files(_PACKAGE).joinpath("assets", "themes")
    return tuple(sorted(
        entry.name
        for entry in themes_root.iterdir()
        if (
            entry.is_dir()
            and _THEME_ID_RE.fullmatch(entry.name)
            and entry.joinpath("theme.json").is_file()
        )
    ))


def get_theme(theme_id: str) -> ThemeDefinition:
    """Load and validate a packaged theme definition by ID."""
    if not isinstance(theme_id, str) or not _THEME_ID_RE.fullmatch(theme_id):
        raise ThemeError("Theme ID must be a lowercase identifier.")
    return _load_theme_definition(theme_id)


def load_theme_stylesheet(
    theme_id: str,
    features: Iterable[str] = (),
    scope_class: str | None = None,
) -> str:
    """Assemble a card-scoped v4 stylesheet from a theme manifest.

    Base stylesheets are emitted first. Feature stylesheets follow the order
    declared by the manifest, regardless of the order supplied by the caller.
    Repeated stylesheet filenames are included only once.
    """
    theme = get_theme(theme_id)
    requested_features = _normalize_features(features, theme)
    selector = _card_scope_selector(scope_class)

    stylesheet_names = list(theme.base_stylesheets)
    for feature, names in theme.feature_stylesheets.items():
        if feature in requested_features:
            stylesheet_names.extend(names)

    ordered_unique_names = tuple(dict.fromkeys(stylesheet_names))
    stylesheet_parts = []
    theme_root = files(_PACKAGE).joinpath("assets", "themes", theme.id)
    for filename in ordered_unique_names:
        resource = theme_root.joinpath(filename)
        if not resource.is_file():
            raise ThemeError(
                "Theme {!r} references missing stylesheet {!r}.".format(
                    theme.id, filename
                )
            )
        css = resource.read_bytes().decode("utf-8")
        if _CARD_SCOPE_TOKEN not in css:
            raise ThemeError(
                "Theme stylesheet {!r} is missing the card-scope placeholder.".format(
                    filename
                )
            )
        stylesheet_parts.append(css.replace(_CARD_SCOPE_TOKEN, selector))

    if not stylesheet_parts:
        return ""
    return "\n\n".join(stylesheet_parts).rstrip() + "\n"


@lru_cache(maxsize=None)
def _load_theme_definition(theme_id: str) -> ThemeDefinition:
    theme_root = files(_PACKAGE).joinpath("assets", "themes", theme_id)
    manifest_path = theme_root.joinpath("theme.json")
    if not manifest_path.is_file():
        raise ThemeError("Unknown theme {!r}.".format(theme_id))

    try:
        manifest = json.loads(manifest_path.read_bytes().decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ThemeError(
            "Theme {!r} has an invalid UTF-8 JSON manifest.".format(theme_id)
        ) from exc

    if not isinstance(manifest, Mapping):
        raise ThemeError("Theme manifest must be a JSON object.")
    if type(manifest.get("manifest_version")) is not int or manifest["manifest_version"] != 1:
        raise ThemeError("Theme manifest_version must be 1.")
    if manifest.get("id") != theme_id:
        raise ThemeError("Theme manifest ID must match its directory name.")

    name = manifest.get("name")
    description = manifest.get("description", "")
    if not isinstance(name, str) or not name.strip():
        raise ThemeError("Theme name must be a non-empty string.")
    if not isinstance(description, str):
        raise ThemeError("Theme description must be a string.")

    v4 = manifest.get("v4")
    if not isinstance(v4, Mapping):
        raise ThemeError("Theme manifest must declare a v4 object.")
    base_stylesheets = _validate_stylesheet_list(
        v4.get("base_stylesheets"), "v4.base_stylesheets"
    )
    feature_map = v4.get("feature_stylesheets")
    if not isinstance(feature_map, Mapping):
        raise ThemeError("Theme v4.feature_stylesheets must be an object.")

    normalized_features = {}
    for feature, stylesheets in feature_map.items():
        if not isinstance(feature, str) or not _FEATURE_ID_RE.fullmatch(feature):
            raise ThemeError("Theme feature IDs must be lowercase identifiers.")
        normalized_features[feature] = _validate_stylesheet_list(
            stylesheets, "v4.feature_stylesheets." + feature
        )

    return ThemeDefinition(
        id=theme_id,
        name=name.strip(),
        description=description.strip(),
        base_stylesheets=base_stylesheets,
        feature_stylesheets=MappingProxyType(normalized_features),
    )


def _validate_stylesheet_list(value, path):
    if not isinstance(value, list):
        raise ThemeError("{} must be an array.".format(path))
    names = []
    for filename in value:
        if not isinstance(filename, str) or not _CSS_FILENAME_RE.fullmatch(filename):
            raise ThemeError(
                "{} entries must be simple .css filenames.".format(path)
            )
        names.append(filename)
    return tuple(names)


def _normalize_features(features, theme):
    if isinstance(features, (str, bytes)) or not isinstance(features, Iterable):
        raise ThemeError("Theme features must be an iterable of feature IDs.")
    requested = set()
    for feature in features:
        if not isinstance(feature, str) or not _FEATURE_ID_RE.fullmatch(feature):
            raise ThemeError("Theme feature IDs must be lowercase identifiers.")
        requested.add(feature)

    unknown = requested.difference(theme.feature_stylesheets)
    if unknown:
        raise ThemeError(
            "Theme {!r} does not declare feature(s): {}.".format(
                theme.id, ", ".join(sorted(unknown))
            )
        )
    return requested


def _card_scope_selector(scope_class):
    if scope_class is None:
        return ".anki-component-card"
    if (
        not isinstance(scope_class, str)
        or not _CARD_SCOPE_CLASS_RE.fullmatch(scope_class)
    ):
        raise ThemeError("Invalid Component Mode CSS scope class.")
    return ".anki-component-card." + scope_class
