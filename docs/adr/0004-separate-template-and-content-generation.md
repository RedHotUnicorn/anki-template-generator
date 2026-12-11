# ADR 0004: Separate template generation from note content

- Status: Accepted
- Scope: Product boundary

## Context

The project is intended to reduce the effort of creating Anki card templates. Generating study material or note records is a separate responsibility and complicates the product with data schemas, identity, and import/export semantics.

## Decision

The active product generates templates and installation bundles only. Users create and import note content in Anki using their own workflow. Card-data validation/transformation, TSV/APKG export, GUID/`_note_id` handling, and media packaging are not part of the current CLI.

## Consequences

- The CLI exposes `generate` for Component Mode and Custom HTML Mode.
- There is no card-content exporter or deck generator to document as supported functionality.
- Historical output files that remain in a checkout are snapshots, not evidence that the removed commands still exist.
