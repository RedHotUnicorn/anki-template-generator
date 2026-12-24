# Component Mode v4 — Interaction Action Audit

> **ELI5 —** A keyboard shortcut or Anki User Action is only useful when its action name reaches a real control in the current card. This audit compares configured bindings, runtime registrations, tests, and documented client support.

**Audit date:** 2026-12-24  
**Baseline:** `dev`, after PR #182 and PR #183 were merged.  
**Scope:** Component Mode v4 interactions and the shared Interaction Runtime. This is an implementation audit, not a claim of manual Anki acceptance.

## 1. Shared actions

The shared Interaction Runtime exposes these global action names:

| Action | Current behavior |
|---|---|
| `audio.replay` | Plays one eligible visible audio target, preferring the active section and then later visible sections. Hidden content is skipped. |
| `diagnostics.toggle` | Opens or closes the diagnostics overlay. Hidden by default. |
| `card.section_previous` / `card.section_next` | Moves to the adjacent discoverable card section. The v4 selector covers Content, Relation, Reorder, Answer, Reveal, and Randomized Cloze roots, as well as v3 component wrappers. |
| `list.active.previous` / `list.active.next` | Dispatches to the active list-like control. V3 repeatable lists support Step and Expand, and v3 Hint has progressive reveal behavior. V4 Content currently registers these actions only for `presentation.mode: "step"`. |
| `card.scroll_up` / `card.scroll_down` | Scrolls the card by a viewport-relative amount. Available globally; not bound in the canonical v4 examples. |

The active section is selected from visible sections after initialization and recalculated as the card is scrolled. The v4 selector currently does not include Native Cloze, because that node is emitted as a bare Anki cloze filter rather than a section wrapper.

## 2. V4 component actions

| V4 node / task | Available semantic actions | Canonical example mapping |
|---|---|---|
| Content List, `step` | `list.active.previous`, `list.active.next` | Vocabulary: User Actions 4/5; Left/Right |
| Content List, `expand` | No registered global action at present; the on-card Show more/Show less button works | Vocabulary Examples and Mnemonics use the local button |
| Relation | `relation.option_previous`, `relation.option_next`, `relation.question_previous`, `relation.question_next`, `relation.answer_toggle`, `relation.overview_toggle` | Select binds 2/3, 6, 7. Many-to-many binds 2/3, 4/5, 6, 7, 8 |
| Reorder | `reorder.item_focus_previous`, `reorder.item_focus_next`, `reorder.item_move_up`, `reorder.item_move_down` | User Actions 2/3 focus and 4/5 move; Up/Down and Shift+Up/Down keyboard bindings |
| Reveal | `reveal.<task-id>.previous`, `reveal.<task-id>.next` | User Actions 2/3; Left/Right |
| Answer | No task-specific action; the learner types into the native text input and Back evaluates it | No custom binding in the canonical example |
| Native Cloze | No custom action; rendering and cloze card creation are delegated to Anki | No custom binding |
| Randomized Cloze | No learner-operated action; the runtime chooses one alternative on Front and restores it on Back | No custom binding |

The Relation examples intentionally use User Actions rather than default keyboard bindings. The same semantic action names can be bound through `interaction.keyboard` where a keyboard mapping is appropriate.

## 3. Canonical example bindings

| Example | Keyboard | Anki User Actions |
|---|---|---|
| `01-vocabulary` | R/P: audio replay; Left/Right: active step List; Shift+Up/Down: previous/next section | 1: audio; 2/3: section; 4/5: active step List; 6: diagnostics |
| `02-relation-select` | — | 2/3: option focus; 6: diagnostics; 7: toggle focused option |
| `03-relation-many-to-many` | — | 2/3: option focus; 4/5: question; 6: diagnostics; 7: toggle; 8: Overview |
| `04-reorder` | Up/Down: focus; Shift+Up/Down: move | 2/3: focus; 4/5: move; 6: diagnostics |
| `05-answer-regex` | — | — |
| `06-reveal` | Left/Right: previous/next hint | 2/3: previous/next hint; 6: diagnostics |
| `07-native-cloze` | — | — |
| `08-randomized-cloze` | — | — |

The lack of task-specific bindings for Answer and Cloze is intentional in the current model: Answer uses a text input, Native Cloze delegates to Anki, and Randomized Cloze selects/restores context automatically. It is not evidence that a required User Action mapping was forgotten.

## 4. Findings, gaps, and boundaries

### Validation gap — V4 interaction names are not semantically validated

`config/component_v4.py` currently validates that keyboard and User Action values are non-empty strings and that User Action slot names are between 1 and 8. The JSON Schema does the same structural check. Neither checks that a built-in action name is known, that a task-scoped Reveal ID exists, or that the configured node actually registers the requested action. The shared dispatcher also supports the intentional dynamic `custom.<name>` namespace through `window.customActions`; validation should preserve that extension point rather than reject all non-built-in names.

**Impact:** a typo such as an unknown Relation action can pass configuration validation and fail only when the action is invoked.

### V4 behavior boundary — Content Expand is not wired to active User Actions

The v4 Content runtime registers scoped `.previous` and `.next` handlers only inside its `step` branch. In `expand` mode, Show more/Show less is implemented as an on-card button, but no corresponding active-list action is registered. PR #183 explicitly scoped the global v4 List actions to `step` mode; this is therefore a documented v3/v4 behavior difference, not a binding accidentally omitted from the Vocabulary example.

**Impact:** `list.active.next/previous` works for Vocabulary Definitions (`step`) but does not expand/collapse the Examples or Mnemonics lists (`expand`). Decide whether v4 should preserve v3 interaction parity, keep the current narrower contract, or expose a distinct semantic action for expansion.

### Native Cloze integration boundary — no discoverable section root

The Native Cloze renderer emits Anki's `{{cloze:Field}}` filter directly. It does not wrap the output in a v4 section root. The shared section/audio discovery selector therefore cannot identify a Native Cloze node as an active section.

**Impact:** in a mixed composition, section navigation skips the Native Cloze node and `audio.replay` cannot scope audio discovery to it. This may be an intentional consequence of keeping Native Cloze entirely Anki-native. Do not add a wrapper without verifying that it preserves Anki's native cloze substitution and card-generation behavior.

### Test coverage gap — V4 audio replay lacks direct integration coverage

PR #183 changed audio discovery to use the common v3/v4 section selector. Its Node-backed integration test verifies v4 Content step navigation and movement between v4 sections, but does not exercise audio playback discovery in a standalone v4 section or verify hidden audio filtering across those roots.

**Impact:** CI proves the selector and section navigation path, not the v4 audio-replay behavior changed by the same PR. Add a focused runtime test before treating that path as regression-covered.

### Visual regression gap — committed baselines cover Vocabulary only

The Theme Preview gallery renders the v4 examples, but committed screenshot regression baselines cover only Vocabulary Front/Back across Editorial/Aubade, phone/desktop, and Light/Night. Other v4 families are not protected by committed visual baselines yet.

### Platform boundary — AnkiDroid

The current User Action bridge is documented for AnkiMobile. AnkiDroid-specific User Action integration is not implemented. Do not treat a successful AnkiMobile check as AnkiDroid coverage.

## 5. Verification state

PR #183 was merged into `dev` on 2026-12-24. Its CI jobs passed, but the project owner has not yet manually checked the merged changes in Anki Desktop or AnkiMobile. That check is recorded in the root [TODO](../TODO.md) and the [manual QA procedure](TESTING.md#component-mode-v4-interaction-and-client-qa).

The focused integration test currently covers:
- v4 Content List `step` next/previous behavior and boundary returns;
- section navigation from one standalone v4 root to another;
- active-section state updates during those movements.

It does not cover:
- `audio.replay` against standalone v4 roots;
- hidden audio filtering in v4 Content Lists;
- keyboard/User Action callbacks running inside Anki's actual client bridge;
- Anki WebView rendering, touch/scroll behavior, or Night Mode acceptance.

## 6. Recommended order

1. Complete the manual Anki check for PR #183 and record client versions.
2. Add v4 audio-replay integration tests.
3. Decide whether v4 Content Expand should expose `list.active.previous/next`, then implement or explicitly close that gap.
4. Decide whether Native Cloze needs a wrapper for section/audio discovery.
5. Add semantic action-name and target-availability validation to the v4 config validator, while preserving the `custom.<name>` extension point.
6. Extend visual baselines beyond Vocabulary when the v4 layouts are ready for visual acceptance.
