# Changelog

Notable changes to the project are recorded here. Entries under Unreleased describe the current working tree and are not a release declaration.

## Unreleased

### Added

- Shared agent guidance and product, architecture, status, and testing documentation.
- ADRs for the accepted Component Mode, Custom HTML Mode, Repeatable Field Renderer, and separation of template generation from note content.

### Changed

- Repeatable step controls and `N / Total` now appear in the Component Mode title row; compact CORE and IN CONTEXT sections reduce vertical framing.
- README is a concise project entry point linking to detailed documentation.

### Removed

- Card-data validation and transformation, TSV/APKG export, GUID/`_note_id` handling, and the `genanki` runtime dependency from the active product.
- Legacy card-data examples and export-only QA fixtures.
