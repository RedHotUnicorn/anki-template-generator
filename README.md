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

Команда `generate-all` обходит JSON-файлы рекурсивно, сохраняет структуру исходных подпапок и прекращает неоднозначные конфликты выходных имён до записи файлов. Если хотя бы одна конфигурация ошибочна, команда обрабатывает остальные и возвращает ненулевой код.

Подробное описание режимов, конфигураций, клиентских ограничений и ручной Anki QA находится в документации ниже.

Примеры структурированных коллекций (табличные данные в одном поле Anki): [Choices](examples/collections/choices/README.md) и [SQL Clause Order](examples/collections/sql-order/README.md).

Конфигурации Component Mode используют обязательное поле `"schema_version": 2`; массивы `front` и `back` задают независимые композиции.

## Документация

- [Назначение и границы продукта](docs/PRODUCT.md)
- [Архитектура текущей реализации](docs/ARCHITECTURE.md)
- [Статус и непроверенные возможности](docs/STATUS.md)
- [Автоматические тесты и ручная проверка в Anki](docs/TESTING.md)
- [Принятые архитектурные решения](docs/adr/README.md)
- [Журнал изменений](CHANGELOG.md)
- [Инструкции AI-агентам](AGENTS.md)
- [Рабочий процесс разработки и Pull Request](docs/CONTRIBUTING.md)
