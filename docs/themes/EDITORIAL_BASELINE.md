# Editorial Theme — Frozen Baseline

**Snapshot date:** 2026-12-22  
**Snapshot commit:** `87d7e2e95a3e1309e62d6c3809c184eb6308272d` (the `dev` HEAD used for this baseline)  
**Status:** Editorial v1 is frozen as the visual reference for future work. This is a source snapshot, not a claim that every optional component has completed integrated QA.

## What “frozen” means

This document records the current Editorial theme as the reference visual system. Future themes must be designed independently and must not redefine or silently alter Editorial's visual identity.

The freeze is not a ban on maintenance. Fixes for verified defects, platform regressions, accessibility issues, or broken component states remain allowed. A deliberate visual redesign, token change, or change to a shared composition rule should be proposed separately and reviewed against the current snapshot.

## Accepted visual direction

Editorial is a reading interface with selective soft surfaces:

- Open reading sections are the default; stronger surfaces are reserved for meaningful groups, callouts, and interactive controls.
- Vocabulary cards use the Lexicographic Entry hierarchy: compact metadata, a clear Term anchor, then supporting content in a calm typographic sequence.
- On the Back, information is read as answer, proof, support, and expansion. Thin horizontal rules organize sections; controls stay beside the content they control.
- Typography responds to content length and viewport width. Long words and long explanations must remain readable.
- Light and Night Mode share the same semantic hierarchy and state meanings.
- Collection, Categorize, and Reorder retain their task-specific compositions. Lexicographic Entry layout is not a universal shell for every task.

## CSS ownership and assembly

The theme is CSS-only. Components provide semantic markup and runtime state; Editorial CSS maps those hooks to typography, palette, spacing, surfaces, responsive composition, and state feedback.

The generated stylesheet is assembled by `src/anki_template_generator/runtime/resources.py`:

1. `base.css`
2. `components.css`
3. `repeatable.css`
4. `responsive.css`
5. `components-metadata.css`
6. `night-mode.css`
7. `rich-content.css`
8. Lexicographic Entry modules: `lexicographic-shell.css`, `lexicographic-sections.css`, `lexicographic-controls.css`, `lexicographic-content.css`, `lexicographic-responsive.css`

Additional CSS is appended only when its component is present: `hint.css`, `regex-input.css`, `activity.css`, `sequence.css`, and `collection.css`.

The card-scope placeholder is resolved to the generated card root. Do not remove the scope or introduce unscoped theme selectors. Shared semantic CSS variables live in the Editorial assets; component styles should use those tokens rather than inventing isolated color palettes.

## Frozen source inventory

The blob identifiers below record the exact files present at the snapshot commit. A later change to a file produces a different Git blob SHA.

| Asset | Blob SHA |
|---|---|
| `src/anki_template_generator/assets/themes/editorial/activity.css` | `dce5c82f7f4731ee35de8e631383166ba0622bed` |
| `src/anki_template_generator/assets/themes/editorial/base.css` | `ed5490e8b5a1c2d318f5d8cec31b8bccad442e6c` |
| `src/anki_template_generator/assets/themes/editorial/collection.css` | `928cb6cf858c482a8f1d0dd36d649c0fff115256` |
| `src/anki_template_generator/assets/themes/editorial/components-metadata.css` | `ae8f0c28c21d899cb89ae22925de79de257cb999` |
| `src/anki_template_generator/assets/themes/editorial/components.css` | `0576cc4e501e40b9c137a5185296a24f99850da3` |
| `src/anki_template_generator/assets/themes/editorial/hint.css` | `6a0d0a59e7868c37998a97ffea695119fce772fd` |
| `src/anki_template_generator/assets/themes/editorial/lexicographic-content.css` | `fd17eab6ad4ab14d9a0e3338bda43f7126592530` |
| `src/anki_template_generator/assets/themes/editorial/lexicographic-controls.css` | `ac76ba7b2bb3006f9ccdf71ea97a389c6724c63a` |
| `src/anki_template_generator/assets/themes/editorial/lexicographic-responsive.css` | `224dd2c8fce7555a678c970bbfc9667b378fbe4b` |
| `src/anki_template_generator/assets/themes/editorial/lexicographic-sections.css` | `0883a512db9dea9b2d3cb3fa68facf024764f1d5` |
| `src/anki_template_generator/assets/themes/editorial/lexicographic-shell.css` | `fb72403c43c73537da5afe8dff427d03fd438350` |
| `src/anki_template_generator/assets/themes/editorial/night-mode.css` | `b6bf885bffce9ea9a6eb520cef51be5ce4be2bf3` |
| `src/anki_template_generator/assets/themes/editorial/regex-input.css` | `b6cd35da701ae298ee1dc587ba07c44d4042e46f` |
| `src/anki_template_generator/assets/themes/editorial/repeatable.css` | `17b56085dc8c4fdf1f1280a23f0f9dfbed46d640` |
| `src/anki_template_generator/assets/themes/editorial/responsive.css` | `b9a63e78a007b6fe7853a96d314cf9d4ab2eed10` |
| `src/anki_template_generator/assets/themes/editorial/rich-content.css` | `45e1285dc77e6a8c02a8599b63792e57f4218da5` |
| `src/anki_template_generator/assets/themes/editorial/sequence.css` | `aa02cd980a608353248b01db3e7d5c64caae57aa` |

The loader itself is recorded at `src/anki_template_generator/runtime/resources.py`.

## QA state at the snapshot

- Vocabulary Starter / Lexicographic Entry: owner-approved on 2026-12-21.
- Shared Editorial foundation: CSS modules consolidated in PR #119.
- Categorize and Reorder: Editorial compositions implemented.
- Collection: current CSS pass is implemented; its targeted Anki visual review remains open.
- Hint: manually checked by the owner in Anki on 2026-12-22 and confirmed working.
- Regex Input and Rich Content: targeted Anki review remains open.
- Integrated Editorial review: remains a separate release check.

The snapshot is therefore a stable visual reference, not a blanket QA sign-off for every component and client.

## Rules for subsequent work

1. Preserve Editorial's semantic tokens, Light/Night parity, responsive behavior, reduced-motion handling, keyboard focus, and 44px interactive targets.
2. Keep shared component markup and runtime independent of theme-specific visual treatment.
3. Fixes may be made when tied to a concrete defect and focused regression check.
4. Any intentional visual change must be described as a change to the frozen baseline and reviewed separately.
5. A future theme (for example Retro / Brutalist) gets its own CSS assets and design language. It reuses semantic markup and behavior; it does not inherit Editorial's palette, typography, radii, section layout, or surface decisions.
