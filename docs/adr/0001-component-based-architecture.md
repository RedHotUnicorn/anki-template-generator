# ADR 0001: Component-based template composition

- Status: Accepted
- Scope: Component Mode

## Context

Many users need a reusable template composition but do not want to write HTML for every Anki field. The project already knows the supported component types and can infer note fields from their references.

## Decision

Component Mode accepts JSON Front and Back component arrays and renders them through a fixed set of component renderers. It infers the Anki field list from the component and metadata references. The current component types are `term`, `definition_list`, `example_list`, and `mnemonic`; the only accepted theme is `editorial`.

Repeatable components represent independent Anki fields. Related groups, index-based matching, and a plugin architecture are outside this decision.

## Consequences

- A typical component user configures JSON and installs the generated Front, Back, and Styling.
- Adding a component requires changing the supported renderer/validation and its coverage.
- Users needing arbitrary structure can use Custom HTML Mode.
