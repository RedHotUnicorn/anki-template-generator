# ADR 0001: Component-based template composition

- Status: Accepted
- Scope: Component Mode

## Context

Many users need a reusable template composition but do not want to write HTML for every Anki field. The project already knows the supported component types and can infer note fields from their references.

## Decision

Component Mode accepts JSON Front and Back component arrays and renders them through a fixed set of component renderers. It infers the Anki field list from the component and metadata references. The current component types are `term`, `definition_list`, `example_list`, `mnemonic`, and `rich_content`; the only accepted theme is `editorial`. `rich_content` is non-repeatable and renders a complete Anki field by direct field substitution. Anki handles the substituted content and its normal media references; the generator does not process those media.

Repeatable components represent independent Anki fields. Related groups, index-based matching, and a plugin architecture are outside this decision.

## Consequences

- A typical component user configures JSON and installs the generated Front, Back, and Styling.
- `rich_content` can display mixed user-authored text and markup from one field; it does not add dedicated Image/Audio Components or manage media files.
- Adding a component requires changing the supported renderer/validation and its coverage.
- Users needing arbitrary structure can use Custom HTML Mode.
