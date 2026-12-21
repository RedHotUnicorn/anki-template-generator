# Anki Template Generator

CLI для генерации Anki Front Template, Back Template, Styling и install bundle. Поддерживает JSON-композицию из компонентов и шаблоны, написанные вручную в Custom HTML Mode. Генератор не создаёт содержимое заметок и не упаковывает колоды.

## Быстрый старт

Требуется Python 3.11 или новее. Runtime-зависимостей нет.

```bash
python3 -m pip install .
anki-template-generator generate examples/component_mode/template.json --output /tmp/anki-template-generator-output
anki-template-generator generate-all templates --output .generated

# Локальный запуск из исходного репозитория без установки
python3 generator.py generate examples/component_mode/template.json --output /tmp/anki-template-generator-output

# Проверка воспроизводимости сгенерированных файлов и baseline
python3 scripts/update_baseline.py --check
```

Для пакетной генерации всех шаблонов из каталога используйте:

```bash
python3 generator.py generate-all path/to/templates --output /tmp/anki-template-bundles
```

Команда рекурсивно обходит **все JSON-файлы** в исходном каталоге, генерирует отдельный bundle для каждой корректной конфигурации и сохраняет структуру подпапок в каталоге результата. Например, конфигурация `templates/german/template.json` создаст bundle в `/tmp/anki-template-bundles/german/<template-name>/`. Каталог с исходными файлами не изменяется. По умолчанию результат записывается в `.generated`; параметр `--output` позволяет выбрать другое место. Если одна конфигурация ошибочна, остальные всё равно обрабатываются, но команда завершится с ненулевым кодом. Поэтому в исходном каталоге должны находиться только JSON-конфигурации генератора, а не произвольные JSON-файлы.

По умолчанию `generate-all` также создаёт `combined.css` в корне каталога результата: это объединённая таблица стилей всех успешно сгенерированных bundles в стабильном порядке. Когда несколько сгенерированных Card Types используют **один тип заметок Anki**, достаточно вставить этот файл в общее поле Styling один раз. Индивидуальные `styling.css` сохраняются внутри каждого bundle. Для отключения объединения используйте `--no-combined-css`. Если шаблоны относятся к разным типам заметок, можно использовать отдельный `styling.css` каждого bundle. Важно: CSS из Custom HTML Mode переносится в общий файл без изоляции — авторские селекторы должны быть ограничены собственным namespace.

**Важно: пакетная генерация не устанавливает шаблоны в Anki и не обновляет коллекцию.** Она только создаёт файлы на диске. В Anki шаблоны принадлежат типу заметок: изменение Front, Back и Styling у одного типа заметок обновляет все заметки этого типа, но не затрагивает другие типы заметок. Поэтому для нескольких разных типов заметок установку нужно повторить для каждого типа. Используйте соответствующие файлы из bundle и следуйте его `INSTALL.txt`. Автоматической синхронизации с Anki или массовой установки из `generate-all` сейчас нет.

Подробное описание режимов, конфигураций, клиентских ограничений и ручной Anki QA находится в документации ниже.

Инструмент визуальной проверки: [Theme Preview Lab](docs/THEME_PREVIEW_LAB.md).

Примеры: [Editorial Design Lab](examples/design_lab/editorial_card/README.md), [Vocabulary Card concept previews](docs/design/VOCABULARY_CONCEPT_REVIEW.md), [универсальная тестовая заметка](examples/test_bench/README.md), [HTML-список с аудио](examples/audio_list/README.md), [Choices](examples/collections/choices/README.md), [SQL Clause Order](examples/collections/sql-order/README.md), [Categorize Activity](examples/activity_categorize/README.md), [Sequence Activity](examples/activity_sequence/README.md) и [локальные переопределения CardConfig](examples/local_config/README.md).

Конфигурации Component Mode используют обязательное поле `"schema_version": 3`; массивы `front` и `back` задают независимые композиции.

## Документация

- [Назначение и границы продукта](docs/PRODUCT.md)
- [Архитектура текущей реализации](docs/ARCHITECTURE.md)
- [Статус и непроверенные возможности](docs/STATUS.md)
- [Исследование дизайна Vocabulary Card](docs/research/VOCABULARY_CARD_DESIGN_RESEARCH.md)
- [Три визуальные концепции Vocabulary Card](docs/design/VOCABULARY_CONCEPT_REVIEW.md)
- [Новая постановка редизайна Vocabulary Card](docs/plans/VOCABULARY_CARD_REDESIGN_BRIEF.md)
- [Автоматические тесты и ручная проверка в Anki](docs/TESTING.md)
- [Theme Preview Lab](docs/THEME_PREVIEW_LAB.md)
- [Принятые архитектурные решения](docs/adr/README.md)
- [Журнал изменений](CHANGELOG.md)
- [Инструкции AI-агентам](AGENTS.md)
- [Рабочий процесс разработки и Pull Request](docs/CONTRIBUTING.md)
