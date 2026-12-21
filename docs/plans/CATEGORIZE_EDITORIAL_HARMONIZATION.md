# Categorize — Editorial visual harmonization

**Date:** 2026-12-21  
**Reference:** Approved Concept A — Lexicographic Entry  
**Scope:** Editorial CSS and visual regression tests only. Categorize behavior and markup remain unchanged.

## Goal

Make Categorize immediately recognisable as part of the same Editorial theme as Vocabulary Starter / Lexicographic Entry. This is a visual-system transfer, not a copy of the lexical card's composition.

The shared shell already supplies the common card width, paper canvas, side padding, body scale, and responsive outer measure. Categorize must inherit those instead of inventing a second card shell.

## Visual rules transferred from Concept A

| Concept A rule | Categorize application |
|---|---|
| Quiet metadata strip | The Cities → Categories context and Overview action share a compact 0.72rem metadata row and the single bottom divider. |
| Serif primary term / section titles | The current question, Categories heading, Overview question headings, Back question headings, and Matrix disclosure use Georgia/Times serif with the established Lexicographic scale. |
| Open prose sections | Question, category pool, Overview entries, Back result entries, and matrix disclosure have no nested white/card surfaces. |
| Thin horizontal section rules | Category options and question results use open horizontal separators. |
| Active section between horizontal rules | Focused category / Overview question / Back result use a selected paper tint bounded by horizontal active markers, without the outer vertical rail. |
| Small local controls | Previous / position / Next follow the compact step-navigation proportions; Overview and Matrix overview read like local “Show more” actions. |
| Mobile preserves composition | The same hierarchy remains, controls retain 44px targets, text wraps naturally, and only the matrix layout reflows. |

## Task-specific elements retained

- A checkbox is a Categorize relation affordance. It is not reused for Collection's typed booleans or Sequence's selected move target.
- Selected relation state lives in the checkbox and modest text emphasis.
- Keyboard/controller focus is a separate full-row active treatment with horizontal top/bottom rules and a soft tint.
- Question navigation is local to the current question.
- Back remains hierarchy-first; the matrix is optional and collapsed initially.
- The result legend and relation markers preserve explicit non-colour state cues.

## Explicit non-changes

- No markup or runtime changes.
- No changes to the information architecture approved in the Categorize analysis.
- No changes to Collection or Sequence CSS/behavior.
- No changes to the theme tokens or Night Mode palette; the harmonized CSS uses the existing semantic tokens.
- No changes to schema, Python generator, evaluator, persistence, or User Actions.

## Regression checks

The Categorize UI test suite guards the shared Lexicographic type scale, serif roles, horizontal active-section treatment, 44px controls, absence of nested card surfaces, and absence of the old outer left rail.

CI's Chromium smoke verifies the compiled theme in a browser. Actual Anki Desktop / AnkiMobile WebView rendering, Night Mode, touch behavior, and the final visual comparison with the installed Vocabulary Starter remain manual acceptance checks.
