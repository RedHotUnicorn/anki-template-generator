# Architecture

This document describes the current implementation, not a proposed design.

## Entry point and module layout

The implementation is intentionally concentrated in `generator.py`. The CLI exposes one command, `generate`, and dispatches based on the JSON configuration:

- `mode: "custom_html"` selects Custom HTML Mode.
- `mode: "component"` selects Component Mode.
- Component Mode may omit `mode` when it has `front` and `back` and no `fields` array.

The command writes a subdirectory named after the configured template, containing `front.html`, `back.html`, `styling.css`, and `INSTALL.txt`. It writes a `javascript.js` bundle when the configuration needs the renderer, interactions, or user JavaScript. JavaScript is also embedded in the generated card HTML; the bundle is for inspection and is not installed as a fourth Anki template.

## Component Mode

Component configuration describes `front`, `back`, and a template `name`. Field names are inferred from component and header references; a separate `fields` array is rejected. The only supported theme value is `editorial` (also the default).

Registered component types in `COMPONENT_RENDERERS` are:

- `term`: guarded primary heading.
- `definition_list`: independent repeatable field styled as a definition; CORE eyebrow.
- `example_list`: independent repeatable field styled as an example; IN CONTEXT eyebrow.
- `mnemonic`: independent repeatable field styled as a mnemonic callout.

Header and Back Context are configuration features rendered around components; they are not component types. Header accepts text or field items with left/center/right positions and Front/Back visibility. Back Context supports `none`, compact `primary`, and `full`; an omitted setting normalizes to the legacy `full` behavior using `{{FrontSide}}`.

## Custom HTML Mode

Custom HTML configuration declares note fields and paths relative to its JSON file for Front HTML, Back HTML, Styling, and optional JavaScript. Resource paths are read as UTF-8. Validation checks declared field use and field-name case, conditional blocks, supported filters, special fields, and the placement of `FrontSide`; unfamiliar template syntax is a warning. The source HTML and CSS are packaged, and optional JavaScript is embedded on both sides and retained in the output bundle.

Custom HTML can opt into the shared repeatable renderer with `data-anki-list`. It does not expose Component Mode's JSON Interaction Layer configuration.

## Repeatable Field Renderer

`FIELD_LIST_RENDERER_JS` is the shared browser runtime used by Component Mode and Custom HTML. It:

- splits one field into independent values using a configurable delimiter; a backslash escapes the delimiter and another backslash;
- trims values and skips empty values;
- renders values as text (`textContent`) or trusted HTML (`innerHTML`);
- supports `all`, `limit`, `expand`, and `step`, including earlier `hide`/`overflow`/count attributes;
- creates an expand button below the list, or step controls mounted into a Component Mode title row when one exists;
- keeps per-list state and event bindings on each DOM element.

For `expand`, `initial_visible` is the initial number of visible values; optional `limit` caps the number rendered. The default is one visible value. `limit` requires a positive count. `all` renders all values. Step displays one value and `N / Total`; in Component Mode its navigation sits beside the component title and may wrap on narrow screens. In standalone Custom HTML without a component title row, navigation stays with that list.

## JavaScript and repeat-safe initialization

`ANKI_TEMPLATE_JS_BOOTSTRAP` provides `window.AnkiTemplate.bindOnce(...)`, with event registrations tracked per element. The generated script also has a per-script initialization marker. The list renderer marks processed lists, and the Interaction Layer registers scoped handlers against individual list elements. These guards permit new elements on later cards to initialize while avoiding duplicate handlers on reused or `FrontSide` DOM.

Component Mode's Interaction Layer owns one document keyboard handler. List actions are scoped by an explicit component `id` or a normalized field name. Global actions are `audio.replay`, `card.scroll_up`, and `card.scroll_down`; `custom.name` calls a function in `window.customActions`. User Action bridges expose configured actions as `window.userJs1` through `window.userJs8`, while preserving a pre-existing global of the same name. The runtime does not execute code from JSON.

`audio.replay` triggers existing card audio/replay markup (`.gw-word-audio`, `[data-anki-audio]`, or `.replay-button`); it does not add an audio field or provide an audio file. The current Vocabulary Starter example has no audio field, so its replay binding only has an effect if the user's note type/template supplies matching audio markup.

Keyboard bindings support key names and Ctrl/Alt/Shift modifiers, ignore editable controls, and call `preventDefault()` only when configured. AnkiMobile slots must still be configured in that client.

## Styling and preview

The stylesheet is the embedded `COMPONENT_EDITORIAL_CSS` constant. It includes responsive sizing and `.nightMode` rules. This is one visual system, not a selectable Theme System. There is no Preview Engine that implements Anki's template parser; generated HTML alone cannot confirm how Anki will render conditions or `FrontSide`.
