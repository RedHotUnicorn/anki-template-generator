## Текущая архитектурная задача

- [ ] Исследовать и согласовать универсальную Content Model для одиночных полей, повторяемых составных элементов, целых HTML-документов и списков медиа. Предложение: [UNIVERSAL_CONTENT_MODEL.md](docs/plans/UNIVERSAL_CONTENT_MODEL.md). Поддержка изображений и аудио не реализована.
- [ ] Отложено: исправить цвет Term и проверить его в обычном и Night Mode.

## Идеи для продуктового обсуждения

- линия вверху на ответе
- переключатели 2/4 слишком много места занимают
- карточки подсказок должны быть переделаны. название поля можно расположиь не в главной части.
- тестирование на картинках
- что еще может нейросеть придумать?

### Дополнительные идеи

- Подготовить несколько проверенных визуальных композиций как конфигурации Component Mode.
- Добавить диагностику, которая объясняет, какие runtime-блоки включены и какие поля используются шаблоном.
- Улучшить пошаговые подсказки по созданию полей Anki и установке сгенерированных файлов.
- Оценить доступность сгенерированной разметки: порядок заголовков, видимый фокус, контраст и доступные подписи контролов.


# Deferred Tasks

## Reliability
- [ ] Rename duplicate Rich Content test so both tests execute.
- [ ] Remove stale javascript.js when regenerating into an existing output directory without JavaScript.
- [ ] Synchronize documentation with Component Mode schema v2.
- [ ] Unify CLI error handling for installed and local execution.

## Cleanup
- [ ] Verify and remove accidental root files: index.html, PLACEHOLDER.
- [ ] Refactor large config validator and test module only when necessary.

## Verification
- [ ] Complete manual Anki Desktop QA.
- [ ] Check mobile rendering, Night Mode and interactive behavior.

## Future Features
- [ ] Add Component Mode support for Cloze.
- [ ] Add regex-based answer input component.

## Future Features

- [ ] **Cloze component**
  - Add a native Component Mode component for Anki Cloze fields.
  - Generate the appropriate `{{cloze:Field}}` filter.
  - Document the requirement to use Anki Cloze note type.

- [ ] **Regex answer input component**
  - Add an interactive answer input field.
  - Read the expected answer pattern from a separate Anki field.
  - Validate user input using JavaScript RegExp.
  - Display whether the answer matches.
  - Handle invalid regular expressions safely.
  - Initially support one input and one regex per component.