# Component Mode v4 Theme Architecture

## ELI5

The renderer decides what content and controls exist. A runtime makes those controls work. A theme decides how the resulting card looks. These are separate responsibilities.

## Boundaries

| Layer | Owns | Does not own |
|---|---|---|
| Content renderer | Semantic card markup, Anki field substitutions, stable data hooks | Colors, typography, spacing, task evaluation |
| Runtime | Parsing in the browser, interaction state, persistence, task-specific evaluation | Theme selection, CSS palette, component layout |
| Theme | CSS tokens, visual hierarchy, layout, responsive and Night Mode treatment | Field parsing, task state, answer evaluation, HTML generation |

Relation and Reorder remain distinct task contracts. Their separate runtimes do not imply one shared task layout.

## Theme manifest and loader

A packaged theme lives under `src/anki_template_generator/assets/themes/<theme-id>/` and declares a `theme.json` manifest:

- `manifest_version` versions the manifest format.
- `id`, `name`, and `description` identify the theme.
- `v4.base_stylesheets` lists the CSS foundation in cascade order.
- `v4.feature_stylesheets` maps v4 feature IDs to optional CSS files.

`anki_template_generator.themes` exposes:

- `available_themes()` — discover themes shipped in the package.
- `get_theme(theme_id)` — read a validated immutable theme definition.
- `load_theme_stylesheet(theme_id, features=(), scope_class=None)` — assemble and scope the selected CSS.

Base files are emitted first. Feature files follow the order declared in the manifest, not caller order. Repeated filenames are emitted only once. The loader accepts only simple CSS filenames within the selected theme directory and requires every stylesheet to contain the card-scope placeholder. The final output is ordinary CSS ready to place in Anki's Styling field.

## Current implementation

Only `editorial` is registered.

Its v4 manifest currently includes:

- Shared base tokens and card foundation from `base.css`.
- Night Mode token overrides from `night-mode.css`.
- Dedicated v4 feature CSS for `answer` and `reveal`.

The Editorial manifest declares the other v4 feature IDs—`content`, `relation`, `reorder`, `anki_cloze`, and `randomized_cloze`—with empty stylesheet lists. This is an explicit coverage record, not a claim that those components have finished Editorial layouts. In particular, the v4 theme is not yet a complete visual implementation for every v4 renderer.

## Configuration and integration boundary

Theme identity is deliberately external to `template.json` and CardConfig. V4 schema describes content and behavior; a theme is selected by the generation/application layer and contributes CSS only.

This loader is not connected to the existing v3 CLI or a complete v4 generator. The v3 generator continues using its established Editorial stylesheet path unchanged. Full v4 generation must later pass the selected theme ID and the features actually present on the card to this API, then package the resulting CSS with the generated templates.

No second theme is included yet. A second theme should be added only with an actual, coherent component treatment and its own manifest—not as a copy of Editorial with renamed colors.
