# Примеры Component Mode v3

В этой папке оставлены только примеры, которые нужны для понимания и ручной проверки продукта. Числовой префикс задаёт порядок — от самой простой карточки к насыщенным и интерактивным сценариям. Все JSON здесь исполняемы текущим генератором Component Mode v3.

| Папка | Сценарий | Тип заметки Anki | Что демонстрирует |
|---|---|---|---|
| [01-basic-text](01-basic-text/template.json) | Обычный текст | Basic | Term, Definition, Examples — минимальная карточка без лишних настроек |
| [02-cloze-native](02-cloze-native/template.json) | Нативный Cloze | Cloze | Anki Cloze filter и отдельное требование к типу заметки |
| [03-text-rich](03-text-rich/template.json) | Насыщенная текстовая карточка | Basic | Header, Term, Definition, Examples, Mnemonic, Hint, Rich Content, аудио и CardConfig |
| [04-answer-regex](04-answer-regex/template.json) | Ввод ответа | Basic | Несколько формулировок вопроса, ввод текста, Regex-проверка и Back Reveal |
| [05-collection](05-collection/template.json) | Просмотр таблицы (legacy / заморожен) | Basic | Текущая реализация Collection; пример сохранён на время планирования будущей деактивации и миграции |
| [06-categorize](06-categorize/template.json) | Соотнесение | Basic | Source/Target dimensions, many-to-many Fact и отдельные distractors |
| [07-reorder](07-reorder/template.json) | Восстановление порядка | Basic | Перемешивание строк, действия учащегося, сохранение попытки и числовой канонический порядок |

## Как запускать

Сгенерировать все примеры:

~~~bash
python3 generator.py generate-all examples/v3 --output /tmp/anki-template-examples
~~~

Или один конкретный шаблон:

~~~bash
python3 generator.py generate examples/v3/01-basic-text/template.json --output /tmp/anki-template-basic
~~~

Содержимое заметок не создаётся генератором. Для ручной проверки полей и примеров значений см. [Universal Test Note](../../docs/testing/UNIVERSAL_TEST_NOTE.md).


## Обычная карточка и Cloze

`01-basic-text`, `03-text-rich`, `04-answer-regex`, `05-collection`, `06-categorize` и `07-reorder` устанавливаются в тип заметки Anki на базе Basic. Поля этого типа заметок настраиваются отдельно; список нужных полей указан в [тестовой заметке](../../docs/testing/UNIVERSAL_TEST_NOTE.md).


`02-cloze-native` требует отдельный тип заметки Anki Cloze и поле `Text`. Нативный Cloze остаётся ответственностью Anki.

## Статус legacy Collection

`05-collection` остаётся исполняемым примером текущего schema v3 и сохранён для совместимости. Новые функции и дальнейшая визуальная доработка не планируются; будущее удаление компонента требует отдельного решения о замене и миграции. Не путать Collection (пассивный просмотр типизированных строк) с задачей Select, которая должна принимать и оценивать ответ учащегося.

## Границы текущих примеров

- `05-collection` показывает текущий v3 `collection`: он автоматически выбирает строки для отображения, но **не принимает ответ учащегося и не оценивает его**. Boolean-колонка — часть данных, показанная на Back, а не Select.
- Select с `Boolean ~ Text` — предлагаемый будущий контракт задачи выбора, а не уже реализованный компонент.
- Randomized Cloze с выбором альтернативного контекста — отдельная будущая возможность; текущий пример демонстрирует только нативный Cloze Anki.
- Старые шаблоны, которые нужны только автотестам, находятся в `tests/fixtures/`. Это не пользовательские примеры.
- Исторические визуальные макеты перемещены в `docs/design/archive/design_lab/`.
