# Instructions for AI agents

These instructions apply to Codex, GitHub Copilot, and other agents working in this repository. Read this file before changing project files. `.github/copilot-instructions.md` adds Copilot-specific workflow notes; it does not replace or duplicate the project documentation.

## Source of truth

- `docs/PRODUCT.md` defines the product purpose and boundaries.
- `docs/ARCHITECTURE.md` describes the implementation visible in the current source.
- `docs/STATUS.md` distinguishes implemented behavior, automated coverage, and client-side QA that has not been done.
- `docs/TESTING.md` contains commands and the manual Anki procedure.
- `docs/adr/` records accepted decisions only. Proposals and future work do not belong there until accepted.
- `README.md` is the short entry point and links to these documents.
- When documentation and implementation disagree, inspect the current code and tests, then update the relevant documentation. Never describe a plan or an unverified client behavior as implemented or tested.

## Scope and implementation

- Keep the product focused on generating Anki Front, Back, Styling, and installation bundles.
- Do not add card-content generation, note-data validation/import, deck packaging, TSV/APKG export, GUID or `_note_id` processing unless the user explicitly changes the product scope.
- Preserve the current Component Mode, Custom HTML Mode, and shared Repeatable Field Renderer. Prefer small changes within the existing `generator.py` module; do not introduce a plugin system, server, UI, or dependencies without an explicit request.
- Preserve compatibility behavior and existing examples unless the task specifically asks to change them.
- Follow the user's requested scope. An explicit task authorizes the work it describes; do not add unrelated work or impose an extra approval step.

## Git and user changes

- Before work, run `git status --short --branch` and inspect existing changes.
- Treat all pre-existing modified, deleted, and untracked files as user work. Preserve them; do not overwrite, remove, or hide them as cleanup.
- Never run `git reset`, `git clean`, `git stash`, `git checkout`, or `git switch`. Do not create commits, push, merge, or rebase unless a later explicit task authorizes it.
- Make the smallest scoped edit. Do not rewrite an entire file when a focused change is sufficient.

## Verification

- For code changes, inspect callers and relevant tests first. Run the relevant tests; run the full suite when requested or when the change affects shared behavior.
- For documentation changes, verify statements against code/tests/examples and run `git diff --check` when requested.
- Report checks that were not run and Anki-client behavior that was not manually verified.
- Do not modify tests, project configuration, generated examples, or unrelated files unless the user asks for that work.
