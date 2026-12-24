# Примеры

> **ELI5 —** В репозитории есть два формата шаблонов: поддерживаемый v3 и новый breaking-контракт v4. Оба формата уже принимаются CLI, но это отдельные пути генерации.

| Версия | Каталог | Назначение |
|---|---|---|
| v3 | [examples/v3](v3/README.md) | Сохраняемый legacy-путь Component Mode. Конфигурации используют `schema_version: 3`. |
| v4 | [examples/v4](v4/README.md) | Активный контракт Component Mode с каноническими конфигурациями и исходными значениями Anki-полей. Конфигурации используют `schema_version: 4`. |

Оба формата можно генерировать через CLI:

~~~bash
python3 generator.py generate-all examples --output /tmp/anki-template-examples
~~~

`generate-all` обходит каталоги v3 и v4, создаёт bundle для каждого `template.json` и пропускает sidecar-файлы `note-fields.json`. Генератор создаёт шаблоны, CSS и необходимые runtime-файлы; он не создаёт заметки или колоды и не устанавливает шаблоны в Anki.

V4 намеренно не является миграционным слоем поверх v3. Подробности контрактов находятся в [Schema v4](../docs/SCHEMA_V4.md) и [Implementation status](../docs/STATUS.md).
