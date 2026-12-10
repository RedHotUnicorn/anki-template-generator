# ATG QA fixture — Content Renderer / APKG / TSV

Небольшой набор входных файлов для ручной проверки текущего Anki Template Generator.

## Файлы

- `config.json` — Basic note type, обязательные `model_key` и `model_name`, один обычный текстовый столбец и три JSON-поля.
- `cards.json` — две тестовые карточки. Первая проверяет несколько элементов и HTML escaping; вторая — пустые необязательные списки.
- `cards.jsonl` — те же две карточки в формате JSON Lines для отдельной проверки чтения JSONL.

В карточках намеренно **нет `_note_id`**: в описанном текущем состоянии Note Identity V1 ещё не реализован. Этот набор проверяет Content Renderer и экспорт, но не стабильное обновление заметок по пользовательскому ID.

## 1. Проверь доступные CLI-команды

Из корня репозитория:

```bash
uv run python generator.py --help
uv run python generator.py export-tsv --help
uv run python generator.py export-apkg --help
```

## 2. Экспорт APKG

Если синтаксис локального `--help` совпадает с текущим CLI:

```bash
uv run python generator.py export-apkg config.json cards.json qa-content-renderer.apkg --deck-name "ATG QA - Content Renderer"
```

Для JSONL вместо JSON:

```bash
uv run python generator.py export-apkg config.json cards.jsonl qa-content-renderer-jsonl.apkg --deck-name "ATG QA - JSONL"
```

## 3. Экспорт TSV

Используй позиционные аргументы из `export-tsv --help`. Ожидаемый результат для этой конфигурации — TSV с `#html:true`, колонкой для каждого поля схемы и HTML в значениях `Definitions`, `Examples` и `Mnemonics`.

## 4. Что проверить в Anki Desktop

Импортируй APKG в отдельный тестовый профиль Anki Desktop. Для TSV сначала используй тот же note type, созданный импортом APKG, затем импортируй TSV и проверь сопоставление колонок и включённый HTML.

Проверь:

1. `Энтропия` находится на Front.
2. На Back выводятся три определения, три примера и две мнемоники.
3. Значения `<`, `>`, `&` и `<b>...</b>` в `Notes` отображаются как обычный текст, а не как HTML-разметка.
4. У `Эмерджентность` пустые `Examples` и `Mnemonics` не создают пустых блоков.
5. Порядок элементов сохранён.
6. APKG и TSV выглядят одинаково.
7. Night Mode не ухудшает читаемость.

## 5. Отдельная проверка стабильных ID модели

Экспортируй тот же `config.json` в другую колоду, изменив только `--deck-name`. Внутри Anki/APKG ожидается тот же `model_id`, поскольку он зависит от `model_key`, но другой `deck_id`, поскольку он зависит от имени колоды.

## Ограничения

- Этот fixture не проверяет Cloze.
- Этот fixture не проверяет `_note_id` и стабильный `Note.guid`.
- Этот fixture не содержит сгенерированных APKG/TSV: они должны быть созданы текущей локальной версией проекта, чтобы тестировать именно её код.
