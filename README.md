# Anki Template Generator

CLI для генерации Anki Front Template, Back Template, Styling и install bundle. Поддерживает JSON-композицию из компонентов и шаблоны, написанные вручную в Custom HTML Mode. Генератор не создаёт содержимое заметок и не упаковывает колоды.

## Быстрый старт

Требуется Python 3.11 или новее. Runtime-зависимостей нет.

```bash
python3 -m pip install .
anki-template-generator generate examples/v3/01-basic-text/template.json --output /tmp/anki-template-generator-output
anki-template-generator generate-all templates --output .generated

# Локальный запуск из исходного репозитория без установки
python3 generator.py generate examples/v3/01-basic-text/template.json --output /tmp/anki-template-generator-output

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

Инструмент визуальной проверки и screenshot regression: [Theme Preview Lab](docs/THEME_PREVIEW_LAB.md).

Канонические примеры карточек, отсортированные от простого к насыщенному: [каталог примеров](examples/README.md). Для ручной проверки нескольких шаблонов одной заметкой используйте [универсальную тестовую заметку](docs/testing/UNIVERSAL_TEST_NOTE.md). Старые визуальные макеты больше не входят в runnable examples.

Генератор поддерживает Component Mode со `schema_version: 3` и новый breaking-контракт v4. Контракт v4 описан в [Schema v4](docs/SCHEMA_V4.md) и [`schemas/component-v4.schema.json`](schemas/component-v4.schema.json); пути генерации v3 и v4 остаются отдельными.

## Документация

- [Назначение и границы продукта](docs/PRODUCT.md)
- [Component Mode — schema v4](docs/SCHEMA_V4.md)
- [Архитектура текущей реализации](docs/ARCHITECTURE.md)
- [Статус и непроверенные возможности](docs/STATUS.md)
- [Текущие TODO](TODO.md)
- [Аудит Interaction Actions v4](docs/INTERACTION_ACTION_AUDIT.md)
- [Исследование дизайна Vocabulary Card](docs/research/VOCABULARY_CARD_DESIGN_RESEARCH.md)
- [Три визуальные концепции Vocabulary Card](docs/design/VOCABULARY_CONCEPT_REVIEW.md)
- [Новая постановка редизайна Vocabulary Card](docs/plans/VOCABULARY_CARD_REDESIGN_BRIEF.md)
- [Автоматические тесты и ручная проверка в Anki](docs/TESTING.md)
- [Theme Preview Lab](docs/THEME_PREVIEW_LAB.md)
- [Принятые архитектурные решения](docs/adr/README.md)
- [Журнал изменений](CHANGELOG.md)
- [Инструкции AI-агентам](AGENTS.md)
- [Рабочий процесс разработки и Pull Request](docs/CONTRIBUTING.md)
