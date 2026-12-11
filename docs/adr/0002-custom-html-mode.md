# ADR 0002: Retain Custom HTML Mode

- Status: Accepted
- Scope: Template authoring

## Context

Fixed components cannot represent every custom layout or Anki template expression.

## Decision

Keep Custom HTML Mode as an advanced path where the user supplies Front HTML, Back HTML, Styling, declared fields, and optional JavaScript. The generator validates supported template references and packages those resources. It does not rewrite user-authored templates into Component Mode.

## Consequences

- Component Mode remains the structured default path; Custom HTML remains available for full markup control.
- The validator recognizes known Anki fields, conditions, and filters and warns about syntax it cannot recognize; it is not a full implementation of Anki's template engine.
- Custom HTML can opt into the shared repeatable renderer using `data-anki-list`.
