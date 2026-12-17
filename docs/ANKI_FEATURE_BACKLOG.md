# Deferred Anki integration ideas

This document parks ideas from the Anki-specific review. They are intentionally **not part of the current implementation work**. Revisit them only when a concrete use case justifies the added schema, UI, or compatibility surface.

## Native Anki template integration

- [ ] **Answer scrolling:** optionally add Anki's `id="answer"` target to the Back template so Anki can scroll to the answer automatically, especially on mobile. Decide whether the default target is the first Back component or an explicitly configured component.
- [ ] **Card-generation diagnostics:** warn when the rendered Front may contain no non-empty field content, because Anki does not generate a regular card when its question is empty. Keep the warning distinct from runtime rendering errors.
- [ ] **Special fields and reserved names:** model supported Anki tokens explicitly (`Tags`, `Type`, `Deck`, `Subdeck`, `CardFlag`, `Card`, `FrontSide`) and reject custom field names that conflict with Anki's special names. Keep Front and Back compositions independent; do not inject `FrontSide` automatically.
- [ ] **Text-to-speech:** consider an optional native `tts` renderer with language/voice settings and documented Anki client-version requirements. Include cloze-only behavior only if a real use case needs it.
- [ ] **Native type-answer:** consider a separate component backed by Anki's `{{type:Field}}` / `{{type:nc:Field}}` feature. This must remain distinct from the existing Regex Input component; document native limitations such as one comparison per card and single-line input.
- [ ] **Cloze context:** consider optional per-deletion context using Anki's `c1`, `c2`, … conditional sections. Keep the existing `cloze` component a thin native-filter wrapper until this is required.
- [ ] **Browser Appearance:** investigate separate generated Browser Question/Answer templates and installation guidance. This is separate from the review-card Front/Back templates.

## Presentation and language support

- [ ] **Platform-aware CSS:** selectively use Anki's platform classes (for example `.mobile`, `.iphone`, `.ipad`, `.android`) for client-specific layout fixes after manual QA demonstrates a need.
- [ ] **RTL and language filters:** evaluate explicit support for right-to-left fields and Anki filters such as `furigana`, `kana`, and `kanji`.
- [ ] **Template assets:** document and, if justified, support packaging static fonts/media referenced by templates. Account for Anki's media-check behavior and the special naming convention for template-only assets.

## Scope boundaries

The following remain outside this template-generator POC unless its purpose changes:

- Deck creation, note/card data import, TSV/APKG generation.
- Scheduler, intervals, review queue, burying siblings, and other features already owned by Anki.
- Automatically copying every Front component to Back or forcing `FrontSide`.

## Revisit criteria

Prefer implementing one focused capability at a time, with:
1. a concrete learning-card use case;
2. a clear schema/API decision;
3. a compatibility note for Anki Desktop and mobile clients;
4. generator tests plus manual Anki verification where runtime behavior is client-dependent.
