# Concept A — Anki implementation prototype

An isolated, generated Anki card that translates the approved **Lexicographic Entry** composition into the existing Component Mode components. It adds one optional display setting, `show_field_name`, for informational section headings; no new component, runtime, or production Editorial CSS is introduced.

This sample deliberately puts a complete German sentence in `Term`. The Front treats it as readable prose; the Back repeats it as a compact identity anchor before the meaning.

The overlay stylesheet is tied to the exact `template.json` content through the generated card scope class. When the prototype config changes, its scope selector in `vocabulary-starter.css` must be refreshed as well; a regression test checks that they remain aligned.

## 1. Use the existing generation workflow

From the repository root, run the usual batch generation:

```bash
python3 generator.py generate-all examples
```

The normal output is `.generated/`; it contains each template bundle and the shared `combined.css`.

In the target Anki note type's shared **Styling** field:

1. Paste the generated `.generated/combined.css` as usual.
2. Append the contents of `examples/design_lab/editorial_card/vocabulary-starter.css` **after the combined CSS**, at the very end.

Do not append this bundle's individual `styling.css` again on top of `combined.css`: its generated theme CSS is already included in the combined file. Keep this overlay last so its scoped design rules take precedence over the shared theme styles. It targets only the generated scope class for the current `template.json`; other bundles in `combined.css` are not restyled.

Use the generated Front and Back templates for the **Concept A Anki Prototype** card type. Keep it in the isolated test note type; do not install it over the regular Vocabulary Starter note type.

## 2. Create these Anki fields

Create the fields with these exact names:

1. `Term`
2. `Definitions`
3. `Examples`
4. `Mnemonics`
5. `Hints`
6. `Language`
7. `POS`
8. `CEFR`
9. `DecisionMedia`

Add one note using the following sample values.

### Term

```text
Obwohl ich mich seit Wochen auf den Umzug vorbereitet hatte, wurde mir erst am letzten Abend bewusst, wie viele Dinge noch erledigt werden mussten.
```

### Definitions

```text
Erst sehr spät wurde mir klar, dass noch mehrere Aufgaben offen waren. | Erst am Ende bemerkte ich, wie viel noch zu erledigen war.
```

### Examples

```text
Erst kurz vor dem Termin wurde mir bewusst, dass ich das Formular noch abschicken musste. | Mir wurde erst nach dem Gespräch klar, welche Folgen die Entscheidung haben könnte.
```

### Mnemonics

```text
erst am letzten Abend = only at the very last moment. | bewusst werden = to become aware; to realize.
```

### Hints

```text
Was wurde erst am letzten Abend deutlich? | Ich hatte unterschätzt, wie viel noch zu tun war.
```

### POS

```text
Konzessivsatz
```

### CEFR

```text
B2
```

### DecisionMedia

```html
<h3>Eine schwierige Wahl</h3>
<p>Mehrere Möglichkeiten liegen vor dir. Vergleiche ihre Folgen und wähle bewusst.</p>
<p><audio controls preload="none" src="entscheidung.mp3"></audio></p>
<p>[sound:entscheidung.mp3]</p>
```

## 3. What this iteration changes

- The configured `label` is the primary heading and starts at the left content edge. Component-role text remains internal metadata but is hidden visually in this Concept A reading interface.
- The underlying Anki field name is optional: set `show_field_name: true` to display it as a quiet secondary annotation. It defaults to `false`; an explicitly empty `label` suppresses the title; when `label` is omitted, the existing humanized field-title fallback remains. A generated fallback is not repeated as a field-name annotation.
- Controls stay in their own right-hand column. Rich Content has no control column, so its label starts at the same left content edge.
- Repeatable controls use a 32px visual row; transparent hit areas extend 6px above and below each button. The 44px touch target is preserved. Step-button margins are explicitly reset to defeat Anki Desktop's global `button` margin.
- Active sections use a more legible selected-surface tint and visible horizontal boundaries in both Light and Night Mode. The Back Term remains an identity anchor and does not display the old vertical active rail.
- Sections have deliberately restored breathing room above/below the divider and between heading and content; the first Back section no longer inherits the packaged theme's extra top margin after Term.
- Front Hint remains full-width; the long-Term typography is retained.

## 4. Focused review in Anki

Keep the review to this one card and the exact behavior being prototyped:

1. **Heading hierarchy:** Meaning, In context, Memory cue, and Additional material begin at the left content edge. Component-role words such as DEFINITION and CONTENT are not displayed.
2. **Optional field name:** Additional material is followed by a quiet `DecisionMedia` annotation. Remove `show_field_name: true` from that component to hide it; the default is off.
3. **Active section and final navigation:** the active section should be easy to notice without a vertical rail. Navigate to the final Rich Content section and confirm it remains active at the bottom of the card rather than snapping back to Mnemonic.
4. **Desktop margin reset:** confirm step buttons compute to `margin: 0px` in Anki Desktop and heading height stays near 32px instead of 72.5px.
5. **Touch targets:** test the full vertical tap area around both step arrows and `Show more`, including the transparent extension above and below each visible button.
6. **Hidden labels:** a list with `show_label: false` keeps its navigation on the right without reserving space for hidden text.
7. **Active section:** use User Actions 2/3 to move the active state. The active state should be clearly noticeable but remain restrained; horizontal top/bottom boundaries should frame the tint.
8. **Spacing:** confirm Definition begins at the same divider-to-heading rhythm as the following sections; there should be no extra gap after Term. Check heading-to-content and between-section spacing, including audio/Rich Content.
9. **Front:** the long Term wraps naturally. Hint spans the available content width; reveal both hint levels.
10. **Responsive and Night Mode:** confirm long labels and optional field-name annotations wrap without moving controls below them or causing horizontal overflow; make one Night Mode spot check.

### Existing User Action mapping (unchanged)

| Action | Meaning |
|---|---|
| 1 | Replay visible HTML audio |
| 2 | Previous card section |
| 3 | Next card section |
| 4 | Previous item in active repeatable list |
| 5 | Next item in active repeatable list |
| 6 | Toggle Diagnostics |

## 5. Scope and limitations

- The template uses the existing Component Mode v3 schema and existing components only.
- The CSS is an appended, isolated design layer for this test note type; it does not change packaged Editorial theme assets.
- The sample is intentionally sentence-length. It does not establish automatic font-size selection for a mix of very short and very long Term values in the same note type.
- No Anki client rendering has been verified by this PR. The owner review in Anki is the acceptance check for the visual prototype.

## 6. Phase 0 composition proof-point review

Use the same generated card type with several notes. Do not change the template between notes; the purpose is to test whether the existing field mapping and flat component arrays cover the real content variation.

Create these representative notes:

| Case | Language / POS / CEFR | Term | Definitions | Examples | Mnemonics | DecisionMedia |
|---|---|---|---|---|---|---|
| Baseline | Deutsch / Konzessivsatz / B2 | The long sentence above | Two items | Two items | Two items | HTML/audio sample |
| Minimal | Deutsch / (empty) / (empty) | `doch` | One short item | (empty) | (empty) | (empty) |
| Sparse metadata | (empty) / Nomen / (empty) | `Entscheidungsfreiheit` | Three long items | One long multiline item | One long item | (empty) |
| No metadata | (empty) / (empty) / (empty) | `doch` | One item | One item | (empty) | (empty) |
| Alternate metadata | Alltagssprache / Redewendung / C1 | `ins Gewicht fallen` | One item | Three items | (empty) | Long explanatory HTML |

For each note, inspect Front and Back:

1. **Metadata:** with all three fields populated, confirm the three positions read naturally. With one or two fields empty, check whether remaining values look intentionally placed rather than stranded in a three-column grid. With all three empty, check whether the header leaves any visible divider or vertical gap.
2. **Term:** compare the short word and long German compound with the sentence-length baseline. Check natural wrapping and whether the fixed `font_size` remains acceptable for the whole note type.
3. **Independent lists:** Definition and Example counts deliberately differ. Confirm that each list navigates independently and no visual treatment implies that item 1 in one list is paired with item 1 in the other.
4. **Optional sections:** empty Mnemonics and DecisionMedia should disappear without empty section headings, rules, or excess spacing.
5. **Lexical core:** Definition and Example should read as one coherent answer region while remaining independent sections with their own controls and active states.
6. **Prominence:** Meaning should read as the primary answer; examples should remain comfortable prose; mnemonic should be visible but supporting. The long example and long mnemonic cases test whether those role defaults remain readable without per-component prominence settings.
7. **Responsive:** inspect the sparse-metadata and long-content cases at narrow phone width. Check wrapping, horizontal overflow, control placement, and section rhythm.
8. **Night Mode:** one targeted check with the sparse-metadata and long-content cases.

Record any actual failure with the specific note/case and screenshot or observation. Do not add a schema option or grouping primitive to solve a hypothetical issue. If a failure appears, first determine whether it is a CSS-only composition issue or a real data/DOM limitation.

The header now maps three Anki fields (`Language`, `POS`, `CEFR`) instead of including a permanent literal `DEUTSCH` item. This makes the all-empty metadata case testable while keeping the mapping generic.
