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
| [06-reveal](06-reveal/) | Progressive hint | Постепенное раскрытие списка подсказок |
| [07-native-cloze](07-native-cloze/) | Native Cloze | Scalar и нативный Anki Cloze |
| [08-randomized-cloze](08-randomized-cloze/) | Randomized Cloze | Выбор одного Cloze-контекста на Front и восстановление на Back |

## Статус использования

V4-генерация подключена к CLI. Все восемь шаблонов можно сгенерировать одной командой: `anki-template-generator generate-all examples/v4 --output generated-v4`. Команда обрабатывает `template.json` и пропускает `note-fields.json`.\n\nСгенерированные файлы пока предназначены для проверки полноты генерации и runtime assembly. Это не означает, что все семейства прошли ручную проверку в Anki; целевые Desktop/AnkiMobile проверки остаются отдельным этапом.

`note-fields.json` — компактные fixtures исходных Anki field values. Они помогают тестам читать те же сценарии, которые будут использоваться при будущей ручной проверке; это не формат генератора заметок.
