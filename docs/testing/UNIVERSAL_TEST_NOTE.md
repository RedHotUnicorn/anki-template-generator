# Universal Test Note

Эта заметка позволяет вручную проверять все канонические Basic-примеры, меняя только установленный Card Type. Она не является конфигурацией генератора.

## 1. Создай один тип заметки Basic

Назови его `ATG Test Bench` и добавь поля в точности с такими именами:

`Term`, `Definitions`, `Examples`, `Mnemonics`, `Hints`, `POS`, `CEFR`, `DecisionMedia`, `CardConfig`, `AnswerRegex`, `Questions`, `Question`, `Rows`, `Cities`, `Categories`, `CityCategories`, `CategoryDistractors`, `Clauses`.


## 2. Пример значений полей

### Term
~~~text
die Entscheidung
~~~

### Definitions
~~~text
Eine Wahl zwischen zwei oder mehreren Möglichkeiten. | Das Ergebnis eines bewussten Abwägens verschiedener Optionen.
~~~

### Examples
~~~html
<p><strong>Nach langem Überlegen</strong> traf sie eine Entscheidung.</p> | <p>Wir müssen heute eine Entscheidung treffen.</p>
~~~

### Mnemonics
~~~text
entscheiden → die Entscheidung: the ending -ung often forms a feminine noun. | Imagine a fork in the road: compare the paths, then make a Entscheidung.
~~~

### Hints
~~~text
d__ E___________ | eine Wahl zwischen mehreren Möglichkeiten | das Ergebnis, wenn man Optionen sorgfältig abwägt
~~~

### POS / CEFR
~~~text
Substantiv · feminin
~~~
~~~text
B1
~~~

### DecisionMedia
~~~html
<h3>Eine schwierige Wahl</h3>
<p>Mehrere Möglichkeiten liegen vor dir. Vergleiche ihre Folgen und wähle bewusst.</p>
<blockquote>Nach langem Überlegen traf sie die richtige Entscheidung.</blockquote>
~~~

### AnswerRegex
~~~text
/(die\\s+)?Entscheidung/i
~~~

### Questions
~~~text
Wie heißt „decision“ auf Deutsch? | Welches Substantiv passt zu „eine Wahl zwischen mehreren Möglichkeiten“?
~~~

### Question
~~~text
Welche Schritte gehören zu einer guten Entscheidung?
~~~

### Rows (Boolean ~ Number ~ Text)
~~~text
| true ~ 1 ~ Ziel und Problem klären
| true ~ 2 ~ Informationen sammeln
| false ~ 3 ~ Die erste Möglichkeit ungeprüft wählen
| true ~ 4 ~ Kriterien festlegen
| false ~ 5 ~ Ausschließlich zufällig auswählen
| true ~ 6 ~ Vor- und Nachteile abwägen
~~~

### Cities / Categories / CityCategories / CategoryDistractors
~~~text
Cities:
| berlin ~ Berlin
| munich ~ München

Categories:
| city ~ Stadt
| river ~ Fluss

CityCategories:
| berlin ~ city
| munich ~ city

CategoryDistractors:
| river
~~~

### Clauses
~~~text
| 1 ~ SELECT
| 2 ~ FROM
| 3 ~ WHERE
| 4 ~ GROUP BY
| 5 ~ ORDER BY
~~~

### CardConfig

Для проверки переопределений поля Term и List:

~~~json
{
  "fields": {
    "Term": {"font_size": "medium", "show_label": true},
    "Examples": {"separator": "|", "show_label": true}
  }
}
~~~

Для отдельной проверки Collection ID `matrix` в примере 05:

~~~json
{
  "components": {
    "matrix": {
      "selection": {"mode": "random", "count": 4},
      "front": {"order": "original"},
      "back": {"order": "random"}
    }
  }
}
~~~

## 3. Cloze — отдельная заметка

Создай отдельный тип заметки Anki Cloze с полем `Text`. Пример значения:

~~~text
Nach gründlichem Abwägen traf sie eine {{c1::Entscheidung}}.
~~~

Один Basic Test Bench нельзя использовать для нативного Cloze: Anki требует тип заметки Cloze.
