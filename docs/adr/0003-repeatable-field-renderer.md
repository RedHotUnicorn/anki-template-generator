# ADR 0003: Shared Repeatable Field Renderer

- Status: Accepted
- Scope: Rendering multiple values stored in one Anki field

## Context

One Anki field may contain several independent values that should be displayed as a list without creating additional note fields.

## Decision

Use one browser-side renderer shared by Component Mode and opted-in Custom HTML. It parses a configurable delimiter with backslash escaping, trims values, skips empty items, and treats each item as Anki HTML. Plain text remains valid without markup; markup and HTML media are supported as trusted field content. There is no `item_mode` setting or runtime attribute. Display modes are `all`, `limit`, `expand`, and `step`. Each list keeps its own state and handlers. Typed Collection cells remain text-rendered, and Hint keeps its separate plain-text renderer. Existing hide/overflow/count attributes remain compatibility inputs.

No linked groups or matching list values by index are supported.

## Consequences

- Component Mode defaults to one initially visible item with expand available; explicit `all` displays all values.
- `expand` keeps its control below the list; Component Mode step controls share the component title row.
- The renderer depends on JavaScript in the Anki card WebView, so automated tests do not replace client QA.
