Минимальный пример Anki Template Generator (Custom HTML Mode)

Структура:
  template.json  — конфигурация и список полей
  front.html     — лицевая сторона
  back.html      — обратная сторона
  styling.css    — оформление

Положите каталог minimal-example внутрь репозитория и выполните из корня проекта:

  python3 generator.py generate minimal-example/template.json --output generated

Ожидаемый результат:
  generated/Minimal Example/front.html
  generated/Minimal Example/back.html
  generated/Minimal Example/styling.css
  generated/Minimal Example/INSTALL.txt

Для установки в Anki создайте тип заметки с полями Term и Meaning, затем скопируйте:
  front.html  -> Front Template
  back.html   -> Back Template
  styling.css -> Styling

Тестовая заметка:
  Term:       apple
  Meaning:    a round fruit

На лицевой стороне будет apple, на обратной — apple и a round fruit.
