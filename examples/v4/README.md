# Component Mode v4 — примеры

> **ELI5 —** Каждый каталог содержит `template.json` — конфигурацию карточки — и `note-fields.json` — исходные строки полей, которые подставляет Anki. Это примеры нового контракта, а не переименованные v3-шаблоны.

Все шаблоны используют `schema_version: 4` и проверяются по [JSON Schema](../../schemas/component-v4.schema.json). `note-fields.json` хранит исходные строковые значения Anki-полей, а не JSON-объекты заметок и не экспорт колоды.

| Каталог | Пример | Что показывает |
|---|---|---|
| [01-vocabulary](01-vocabulary/) | Vocabulary | Scalar и List, роли Content, чтение значения и примеров |
| [02-relation-select](02-relation-select/) | Select | Relation с единственной Source-записью |
| [03-relation-many-to-many](03-relation-many-to-many/) | City relations | Relation many-to-many, связи по ID и distractors |
| [04-reorder](04-reorder/) | SQL clause order | Table с числовыми позициями, перемешивание, порядок попытки и User Actions |
| [05-answer-regex](05-answer-regex/) | Question and answer | List prompts, Scalar regex и Term |
| [05-answer-regex](05-answer-regex/) | Question and answer | List prompts, Scalar regex, ввод ответа и оценка на Back |
| [06-reveal](06-reveal/) | Progressive hint | Постепенное раскрытие списка подсказок |
| [07-native-cloze](07-native-cloze/) | Native Cloze | Scalar и нативный Anki Cloze |
| [08-randomized-cloze](08-randomized-cloze/) | Randomized Cloze | Выбор одного Cloze-контекста на Front и восстановление на Back |

## Статус использования

V4-генерация подключена к CLI. Все восемь шаблонов можно сгенерировать одной командой: `anki-template-generator generate-all examples/v4 --output generated-v4`. Команда обрабатывает `template.json` и пропускает `note-fields.json`.

Сгенерированные файлы пока предназначены для проверки полноты генерации и runtime assembly. Это не означает, что все семейства прошли ручную проверку в Anki; целевые Desktop/AnkiMobile проверки остаются отдельным этапом.

`note-fields.json` — компактные fixtures исходных Anki field values. Они помогают тестам читать те же сценарии, которые будут использоваться при будущей ручной проверке; это не формат генератора заметок.

## Interactions in the examples

> **ELI5 —** V4 examples keep the useful keyboard and Anki User Action bindings from v3 where the corresponding v4 runtime action exists. A binding is not copied when the new component has no equivalent action.

| Example | Keyboard | Anki User Actions |
|---|---|---|
| [01-vocabulary](01-vocabulary/) | `R/P`: replay visible audio; Left/Right: step through the active List; Shift+Up/Down: move between card sections | `1`: audio; `2/3`: section previous/next; `4/5`: List previous/next; `6`: diagnostics |
| [02-relation-select](02-relation-select/) | — | `2/3`: previous/next option; `6`: diagnostics; `7`: toggle focused option |
| [03-relation-many-to-many](03-relation-many-to-many/) | — | `2/3`: previous/next option; `4/5`: previous/next question; `6`: diagnostics; `7`: toggle option; `8`: overview |
| [04-reorder](04-reorder/) | Up/Down: focus row; Shift+Up/Down: move row | `2/3`: focus; `4/5`: move; `6`: diagnostics |
| [06-reveal](06-reveal/) | Left/Right: previous/next hint | `2/3`: previous/next hint; `6`: diagnostics |
| [05-answer-regex](05-answer-regex/) | — | — |
| [07-native-cloze](07-native-cloze/) | — | — |
| [08-randomized-cloze](08-randomized-cloze/) | — | — |

The empty mappings are intentional: Answer uses a text input, Native Cloze delegates to Anki, and Randomized Cloze selects/restores context automatically. See the [v4 Interaction Action Audit](../../docs/INTERACTION_ACTION_AUDIT.md) for the complete inventory and known gaps.

The v3 `custom.replayWord` helper only forwarded to `audio.replay`; Vocabulary now binds that action directly to `P`, so it no longer needs a separate JavaScript file.

Some v3 bindings are intentionally not copied:

- `list.active.previous/next` target the active v4 Content List only when its presentation mode is `step`; expanded and static lists have no previous/next state.
- `card.section_previous/next` navigate both legacy v3 wrappers and standalone v4 component sections.
- v3 Categorize question navigation and Overview are included only in the multi-source Relation example; the one-source Select example binds only the controls that apply to its single prompt.

Answer and Cloze examples have no corresponding interaction bindings in their v3 source examples. Native Cloze remains Anki-native.
