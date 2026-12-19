# Editorial Back Concepts — A/B test

Два новых Back для уже существующего типа заметок **ATG Editorial Design Lab**:

- **A — Editorial Dictionary:** открытая словарная статья.
- **B — Study Sheet:** Meaning и In context объединены в одну общую поверхность.

Существующую карточку не меняем. Добавляем рядом два новых Card Types. Поля и тестовая заметка остаются прежними.

## 1. Сгенерируй как обычно

Используй свою обычную команду `generate-all examples` и привычную папку вывода. Никаких новых output-путей и дополнительных команд генерации.

Новые файлы появятся внутри обычного результата:

```text
design_lab/back_concepts/
  editorial_dictionary/Editorial Dictionary A/
    front.html
    back.html
  study_sheet/Study Sheet B/
    front.html
    back.html
```

## 2. Добавь две карточки рядом со старой

В Anki открой **Manage Note Types → ATG Editorial Design Lab → Cards…**

1. Существующий Card Type оставь как есть.
2. Добавь Card Type **Editorial Dictionary A**. Вставь для него Front и Back из папки `Editorial Dictionary A`.
3. Добавь Card Type **Study Sheet B**. Вставь для него Front и Back из папки `Study Sheet B`.

Больше ничего создавать не нужно: тот же Note Type, те же поля и та же тестовая заметка. Anki автоматически создаст для неё две дополнительные карточки.

## 3. Обнови общий Styling один раз

В Anki, в поле **Styling** этого же Note Type:

1. Возьми обычный `combined.css` из результата твоей привычной пакетной генерации.
2. В самый конец добавь содержимое одного файла из репозитория:
   `examples/design_lab/back_concepts/back-concepts.css`.

Это один дополнительный CSS-файл для обоих вариантов. Он изолирован scope-классами A и B; существующий Card Type не затрагивает.

## 4. Сравни A и B

Открой две новые карточки одной заметки и сравни Back:

- Какой вариант выглядит более цельным?
- Хорошо ли связаны Meaning и In context?
- Не конкурируют ли Memory cue и Media с основным ответом?
- Навигация и `Show more` находятся в строке заголовка, выглядят вторично и остаются удобными для нажатия?
- Видна ли активная секция при переходе между компонентами?
- Не ломается ли композиция на узком экране и в Night Mode?

**A** — открытая словарная статья. **B** — более собранный Study Sheet. Front и взаимодействия у них одинаковые.

Production theme и runtime не меняются.
