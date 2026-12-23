# Component Mode v4 — Theme Architecture Contract

> **ELI5 —** A component decides what the learner sees and what happens. A theme decides how that interface looks. A new theme should be able to change the visual language without changing card data, component behavior, or generated markup.

## 1. Responsibility boundary

### Components and runtime own

- Semantic HTML structure and stable class hooks exposed for styling.
- Data parsing, task behavior, selection, persistence, and evaluation.
- Interaction state classes and accessibility semantics.
- The meaning of states such as selected, focused, correct, incorrect, missing, and disabled.

A component must not require a particular palette, font, border, surface, spacing scale, or visual composition to function. Runtime code must not branch on the selected theme.

### Themes own

- Color and semantic state palettes.
- Typography, spacing, radii, borders, and surfaces.
- Visual presentation of component states.
- Responsive layout, Night/Dark appearance, focus indicators, and reduced-motion treatment.
- The composition of a particular card family, provided it uses the component's semantic markup and does not change its behavior.

A theme may give Relation and Reorder different visual compositions. Shared visual tokens do not imply that different tasks must share one layout.

## 2. Selection and scope

> **ELI5 —** The generator chooses one theme while building the Anki template. The selected theme is not part of the note's data.

- Theme selection is a generation-time option: `--theme <id>`.
- The default is `editorial`.
- Theme identity is not stored in `template.json`, the v4 schema, or CardConfig.
- One generated card template uses one selected theme. Runtime theme switching is not part of the contract.
- V3 and Custom HTML theme paths remain separate.

## 3. Packaged theme layout and manifest

> **ELI5 —** A theme is a folder of CSS plus a small JSON file that tells the generator which CSS to include.

Themes currently live under:

```text
src/anki_template_generator/assets/themes/<theme-id>/
  theme.json
  base.css
  ...
```

The current manifest contract is `manifest_version: 1`:

- `id`: lowercase stable identifier; must match the directory name.
- `name` and `description`: human-readable metadata.
- `v4.base_stylesheets`: CSS always included for this theme.
- `v4.feature_stylesheets`: feature-to-CSS mapping for component-specific presentation.

Base stylesheets are assembled first. Feature stylesheets follow manifest order, not template traversal order. A CSS filename referenced more than once is emitted once. This allows multiple features to share one file, as Native Cloze and Randomized Cloze currently do.

The loader validates manifest shape, identifiers, filenames, and referenced file existence. Every stylesheet must contain the card-scope placeholder `__ATG_CARD_SCOPE__`; the generator replaces it with the generated card selector. Theme selectors must remain scoped to that card.

## 4. Feature contract

> **ELI5 —** The generator detects which component families a card uses and asks the selected theme for the matching CSS.

The current v4 feature identifiers are:

| Feature ID | Component family |
|---|---|
| `content` | Scalar, List, and Table Content |
| `relation` | Relation, including its single-source Select presentation |
| `reorder` | Reorder |
| `answer` | Answer / Regex |
| `reveal` | Reveal |
| `anki_cloze` | Native Anki Cloze |
| `randomized_cloze` | Randomized Cloze presentation |

The feature list is derived from the v4 composition; it is not maintained by the theme author.

Current loader behavior is strict: every requested feature must be declared in the selected theme's `feature_stylesheets` mapping. If a feature intentionally needs no additional stylesheet, declare it with an empty array. An omitted feature is treated as an unsupported feature and causes generation to fail; it is not silently ignored.

This strictness is deliberate for the current contract: a theme must explicitly account for every component family it claims to support. Do not weaken this rule without a concrete use case and tests.

## 5. Styling interface

> **ELI5 —** CSS is allowed to change appearance, not the component's meaning or behavior.

- Component class hooks and state attributes used by themes form the styling interface.
- Themes may style those hooks, but must not depend on incidental DOM details that are not part of the component's documented output.
- Shared tokens are a convention within a theme, not a global palette imposed on every theme. A theme defines its own values and can use a different visual vocabulary.
- A theme must not add JavaScript to replace component behavior or change the semantic output.
- A theme must preserve visible keyboard focus, usable touch targets, readable narrow layouts, and meaningful state distinctions.
- Night/Dark appearance and reduced-motion behavior belong to the theme's CSS responsibility where relevant.

The Editorial token names and visual decisions are not mandatory design values for other themes. Editorial's frozen baseline remains unchanged unless a separately reviewed defect or intentional redesign justifies a change.

## 6. Packaging and discovery

> **ELI5 —** Adding a correctly packaged theme folder makes it discoverable; no central list of theme names should need manual editing.

- `available_themes()` discovers packaged theme directories containing a validly named `theme.json`.
- The CLI uses that list for `--theme` choices.
- Theme assets are included through the package's existing asset-resource packaging.
- The selected theme is loaded by ID and assembled by the existing Theme API.

The current scope is packaged themes. External theme downloads, user CSS paths, runtime switching, theme inheritance, and a third-party plugin API are not supported or planned by this contract.

## 7. Multi-theme rollout

> **ELI5 —** We already have the mechanism for more than one packaged theme. The safest proof is to build a genuinely different second theme using the same components, then change the architecture only if that exercise exposes a real limitation.

1. **Foundation — complete.** Manifest-backed discovery, scoped CSS assembly, feature mapping, CLI selection, and package inclusion exist.
2. **Contract — this document.** Record the responsibilities and current manifest/feature behavior so a second theme has a clear target.
3. **Second theme — separate design decision.** Implement an independent visual language using the existing component markup and runtime. It must cover the canonical v4 families; it must not copy Editorial's palette or compositions.
4. **Evidence-led API changes.** If the second theme exposes a concrete limitation, make the smallest compatible change with focused tests. Do not add inheritance, a plugin framework, arbitrary theme configuration, or new abstractions speculatively.

The second theme is an integration test of the boundary, not a reason to rewrite the first theme. Editorial remains the stable reference and must continue to generate unchanged.

## 8. Acceptance criteria for a second theme

- Discovered automatically and selectable through `--theme`.
- Has its own independent base and feature stylesheets.
- Explicitly declares all seven current feature IDs, including empty arrays where no extra stylesheet is required.
- Generates all eight canonical v4 examples.
- Keeps CSS card-scoped and is included in a clean wheel installation.
- Does not require changes to v4 schema, component renderers, browser runtimes, or Anki note data.
- Has focused tests for discovery, manifest validation, feature mapping, CSS assembly, scope replacement, and CLI generation.
- Receives its own source-level and browser-preview review; Anki client QA remains a separate, explicitly scheduled activity.
