# Editorial Back Concepts — A/B comparison

Два варианта Back для одной и той же тестовой заметки:

- **A — Editorial Dictionary:** открытая словарная статья. Meaning и In context без карточных поверхностей; мягкое выделение остаётся только у Memory cue.
- **B — Study Sheet:** Meaning и In context объединены в одну общую мягкую поверхность; дополнительные материалы остаются отдельно.

Front, поля, порядок содержимого и все User Actions в обоих вариантах одинаковые. Навигация и `Show more` находятся в строке заголовка секции; активный маркер Back сохранён.

## 1. Сгенерируй оба варианта

Из корня репозитория выполни:

```bash
python3 generator.py generate-all examples/design_lab/back_concepts --output /tmp/anki-back-concepts

cat examples/design_lab/back_concepts/editorial_dictionary/editorial-dictionary.css \
    examples/design_lab/back_concepts/study_sheet/study-sheet.css \
    >> /tmp/anki-back-concepts/combined.css
```

## 2. Обнови уже созданный тип заметок

Используй существующий **ATG Editorial Design Lab**. Новый Note Type и новые поля создавать не нужно.

В Anki открой **Manage Note Types → ATG Editorial Design Lab → Cards…**

1. В существующем Card Type замени Front и Back на файлы из `editorial_dictionary/Editorial Dictionary A/`.
2. Добавь второй Card Type. Для него используй тот же Front, а Back возьми из `study_sheet/Study Sheet B/`.
3. В общем поле Styling замени содержимое на `/tmp/anki-back-concepts/combined.css`.

Пути к шаблонам:

- A Front: `/tmp/anki-back-concepts/editorial_dictionary/Editorial Dictionary A/front.html`
- A Back: `/tmp/anki-back-concepts/editorial_dictionary/Editorial Dictionary A/back.html`
- B Front: `/tmp/anki-back-concepts/study_sheet/Study Sheet B/front.html`
- B Back: `/tmp/anki-back-concepts/study_sheet/Study Sheet B/back.html`

## 3. Сравни

Используй ту же тестовую заметку `die Entscheidung`, которая уже есть в этом Note Type. После добавления второго Card Type Anki создаст для неё вторую карточку.

Сравни только Back A и Back B:

- Какой вариант выглядит более цельным и завершённым?
- Хорошо ли связаны Meaning и In context?
- Не конкурируют ли Memory cue и Media с основным ответом?
- Навигация и `Show more` находятся в одной строке с заголовком, выглядят вторично и остаются удобными для нажатия?
- Видна ли активная секция при переходе между компонентами?
- Не ломается ли композиция на узком экране и в Night Mode?

Никаких изменений production theme или runtime этот эксперимент не делает. Пока не выберем направление, переносить CSS в основную тему не нужно.
