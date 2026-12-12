# План перехода к модульной архитектуре

> Этот план фиксирует этапы исходного переноса, а не текущую конфигурационную семантику. Актуальные правила Component Mode (обязательный `schema_version: 1`, независимые `front`/`back`, отсутствие `back_context`) описаны в [Architecture](../ARCHITECTURE.md). `FrontSide` остаётся возможностью только для Custom HTML Mode.

## 1. Цель и границы

План описывает перенос существующей реализации в небольшие внутренние модули без смены продукта и без изменения поведения шаблонов. Генератор продолжает создавать Front Template, Back Template, Styling, инструкцию установки и, когда это нужно, исходный JavaScript bundle. Пользователь по-прежнему сам определяет поля заметки и их содержимое.

В миграции сохранялись Component Mode, Custom HTML Mode, Repeatable Field Renderer, Interaction Layer, Editorial CSS, JSON-формат, существовавший на момент подготовки плана, CLI и отсутствие обязательных runtime-зависимостей. Это внутреннее разбиение кода, не plugin API.

## 2. Что есть в репозитории сейчас

### Устройство исходников

`generator.py` — одновременно модуль импорта, CLI entry point и реализация приложения. В файле около 2 000 строк; фактические границы крупных частей таковы:

| Участок | Текущие символы/ответственность | Предлагаемое место |
|---|---|---|
| Строки 10–24 | Версия схемы, наборы полей/типов, regex | `config/constants.py` или соответствующие validator-модули |
| 25–46 | `ANKI_TEMPLATE_JS_BOOTSTRAP` | `assets/runtime/bootstrap.js` |
| 47–241 | `INTERACTION_RUNTIME_JS` | `assets/runtime/interactions.js` |
| 242–621 | `FIELD_LIST_RENDERER_JS` | `assets/runtime/repeatable.js` |
| 622–918 | `COMPONENT_EDITORIAL_CSS` | `assets/themes/editorial/*.css` |
| 919–1107 | Валидация Custom HTML и чтение пользовательских ресурсов | `custom_html/validation.py`, `custom_html/resources.py` |
| 1108–1165 | Сборка JS и встраивание script в HTML | `runtime/bundle.py`, `rendering/scripts.py` |
| 1166–1243 | `generate_custom_html` и упаковка его результатов | `custom_html/generator.py` плюс общий packaging helper |
| 1244–1693 | `validate_component_config`, нормализация и проверки | `config/component.py` |
| 1694–1737 | `_repeatable_component_markup` | `components/repeatable.py` или общий rendering helper |
| 1738–1812 | Рендереры компонентов и `COMPONENT_RENDERERS` | `components/` и `components/registry.py` |
| 1821–1869 | Выбор рендерера и Header | `components/rendering.py` или `rendering/component_page.py` |
| 1870–2016 | `generate_component_template`, сборка сторон и файлов | `component_mode/generator.py`, общий `packaging.py` |
| 2017–конец | `main` и обработка CLI ошибок | `cli.py`; старый модуль станет wrapper’ом |

Границы отражают текущую реализацию, а не требование дробить функции механически. Например, компонентная проверка может быть разнесена по типам только там, где это уменьшает связность; общий порядок нормализации должен остаться явным.

### Текущие пути выполнения

- `main()` разбирает единственную CLI-команду `generate`, читает JSON и направляет его в `generate_custom_html` или `generate_component_template`. Component Mode также определяется по legacy форме `front`/`back` без `fields`.
- Component Mode валидирует и нормализует конфигурацию, собирает Front/Back, подключает нужные runtime-части, пишет файлы в `<output>/<name>/`.
- Custom HTML Mode читает шаблоны, CSS и optional JS относительно JSON-конфига; проверяет ссылки на поля и известные конструкции Anki; встраивает renderer, когда найден `data-anki-list`.
- JavaScript объединяется в `bootstrap → Interaction Layer → Repeatable Renderer → пользовательский JS → сериализованная конфигурация Interaction Layer`. Для Custom HTML путь короче: renderer добавляется при opt-in списком, пользовательский JS остаётся авторским исходником.
- Общая структура результата: `front.html`, `back.html`, `styling.css`, `INSTALL.txt`; `javascript.js` создаётся по необходимости и также встраивается в HTML. Custom HTML сохраняет `javascript.js` как редактируемый источник.
- Пример источника находится в `examples/component_mode/`, сгенерированный снимок — в `examples/generated/Vocabulary Starter/`.

Сверять поведение нужно с кодом и тестами: документация описывает ожидаемые режимы, но не заменяет проверку сгенерированных байтов и Anki-клиента.

### Packaging и точки импорта

`pyproject.toml` использует setuptools, проект `anki-template-generator` версии `0.2.0`, Python `>=3.11`, не имеет runtime-зависимостей и объявляет console script `anki-template-generator = "generator:main"`. Пакетный список сейчас задан как `py-modules = ["generator"]`. README поддерживает оба пути запуска: `python3 -m pip install -e .`, затем `python3 generator.py ...`.

В репозитории `test_generator.py` — единственное найденное место, которое импортирует `generator`. CLI также загружает его как модуль при запуске `generator.py` и через установленный console script. Других импортов `generator` в исходных примерах и документации не найдено.

Тесты обращаются к внутренним именам напрямую: `ANKI_TEMPLATE_JS_BOOTSTRAP`, `INTERACTION_RUNTIME_JS`, `FIELD_LIST_RENDERER_JS`, `main`, `generate_component_template`, `generate_custom_html`, `validate_component_config`, `validate_custom_html`, `validate_custom_html_config`, `_repeatable_component_heading`. Поэтому перенос с удалением этих имён сломает тестовый и потенциальный пользовательский контракт, даже если CLI продолжит работать. На переходный период `generator.py` должен реэкспортировать эти имена из новых модулей; позднее тесты можно постепенно перевести на публичные модульные границы, сохранив wrapper как минимум для `main` и поддерживаемых старых импортов.

## 3. Архитектурные принципы

1. **Component — смысл и структура.** Renderer знает поле, подпись, repeatable-настройки и markup-контракт. Он не хранит CSS и не владеет браузерным состоянием.
2. **Theme — внешний вид.** Editorial CSS задаёт представление общих классов компонентов и repeatable items. Значение темы выбирается конфигурацией, но поддерживается только `editorial`, как и сейчас.
3. **Runtime — поведение в карточке.** Статические JS-ресурсы создают интерактивность. Python выбирает и упорядочивает исходники, но не дублирует их содержимое.
4. **Config — проверенные данные.** CLI передаёт исходный JSON валидатору; дальнейшая сборка получает нормализованную структуру. Не вводить глобальную DI-схему или универсальные hook’и.
5. **Packaging — один путь записи.** Оба режима используют общий низкоуровневый механизм записи bundle и инструкции, сохраняя различия Custom HTML и Component Mode.
6. **Совместимость прежде внутренней чистоты.** На этапах переноса побайтовое содержимое ресурсов и наблюдаемый CLI остаются эталоном.

## 4. Предлагаемое дерево каталогов

```text
src/
  anki_template_generator/
    __init__.py
    __main__.py
    cli.py
    config/
      __init__.py
      common.py
      component.py
      custom_html.py
    components/
      __init__.py
      registry.py
      term.py
      repeatable.py
      rendering.py
    component_mode/
      __init__.py
      generator.py
    custom_html/
      __init__.py
      validation.py
      resources.py
      generator.py
    rendering/
      __init__.py
      scripts.py
      html.py
    runtime/
      __init__.py
      bundle.py
    packaging.py
    assets/
      themes/
        editorial/
          base.css
          components.css
          repeatable.css
          responsive.css
          night-mode.css
      runtime/
        bootstrap.js
        interactions.js
        repeatable.js
generator.py                 # переходный compatibility wrapper
tests/ или test_generator.py  # перенос тестов — отдельным совместимым этапом
```

Начинать можно с текущего `test_generator.py` без переноса его расположения: размещение тестов не блокирует пакетную миграцию. Если тесты позднее перемещаются под `tests/`, это отдельное изменение с сохранением unittest discovery и вызова из корня.

### Ответственность модулей

- `cli.py`: argparse, чтение config-файла, mode dispatch, пользовательские сообщения и преобразование ожидаемых ошибок в код завершения. Не содержит компонентный HTML.
- `config/common.py`: общие проверки типов/строк, нормализованные структуры и константы схемы, если они действительно общие.
- `config/component.py`: проверка Component Mode, нормализация полей, display режимов, Header и Interaction config. Не пишет файлы.
- `config/custom_html.py`: проверка описания Custom HTML config и согласование ресурсов/полей.
- `custom_html/validation.py`: проверка ссылок на поля, условий, фильтров и `FrontSide`.
- `custom_html/resources.py`: чтение UTF-8 ресурсов относительно пути config, защита правил относительных путей.
- `components/registry.py`: простой статический mapping `type → renderer` и, если нужно, описание разрешённых типов. Регистрация остаётся кодом внутри пакета; нет загрузки плагинов, entry points или внешних модулей.
- `components/term.py`, `components/repeatable.py`: markup одного компонента по нормализованной конфигурации. Repeatable renderer общий для Definition, Example и Mnemonic; различия передаются небольшими параметрами/описанием.
- `components/rendering.py`: сборка компонентов конкретной стороны и Header.
- `component_mode/generator.py`: orchestration Front/Back и выбор нужного CSS/runtime для Component Mode.
- `rendering/scripts.py`: безопасное встраивание script tag и пользовательского JS в существующие шаблоны.
- `runtime/bundle.py`: составление runtime-исходника из ресурсов в объявленном порядке; выбор отсутствующих/необязательных частей.
- `packaging.py`: общий контракт файлов, создание выходного каталога, UTF-8 запись с сохранением переводов строк, инструкция установки. Не определяет шаблонную семантику.
- `custom_html/generator.py`: связывает валидацию ресурсов, встраивание runtime и общий packaging; исходные пользовательские HTML/CSS не преобразуются.
- `assets/`: единственный источник CSS/JS-текста; Python-константы после перехода не содержат копии этих блоков.

## 5. Единый Component Registry и будущий rich_content

Сведения о каждом типе компонента должны иметь один источник истины. Не следует поддерживать отдельно `COMPONENT_TYPES`, `COMPONENT_LIST_TYPES`, таблицу default `item_style`, `COMPONENT_RENDERERS` и параллельные списки разрешённых ключей. Вместо них использовать небольшой статический mapping `COMPONENT_REGISTRY`; допустим и `dataclass` для записи описания, но не базовый класс для компонентов.

Например:

```python
@dataclass(frozen=True)
class ComponentSpec:
    identifier: str
    repeatable: bool
    config_keys: frozenset[str]
    default_item_style: str | None
    render_html: Callable[[Mapping[str, object]], str]


COMPONENT_REGISTRY = {
    "term": ComponentSpec(
        identifier="term",
        repeatable=False,
        config_keys=frozenset({"label"}),
        default_item_style=None,
        render_html=render_term,
    ),
    "definition_list": ComponentSpec(
        identifier="definition_list",
        repeatable=True,
        config_keys=frozenset({"id", "separator", "limit", "overflow", "display", "item_mode", "item_style", "label"}),
        default_item_style="definition",
        render_html=render_definition_list,
    ),
    "example_list": ComponentSpec(
        identifier="example_list",
        repeatable=True,
        config_keys=frozenset({"id", "separator", "limit", "overflow", "display", "item_mode", "item_style", "label"}),
        default_item_style="example",
        render_html=render_example_list,
    ),
    "mnemonic": ComponentSpec(
        identifier="mnemonic",
        repeatable=True,
        config_keys=frozenset({"id", "separator", "limit", "overflow", "display", "item_mode", "item_style", "label"}),
        default_item_style="mnemonic",
        render_html=render_mnemonic,
    ),
}
```

Этот mapping определяет множество идентификаторов и repeatable-типы вычисляемо: например, допустимые типы — ключи реестра, а repeatable-типы — ключи записей с `repeatable=True`. Default item style и renderer берутся из той же записи. `config_keys` содержит только параметры конкретного компонента; общие `type` и `field` добавляются валидатором. Общие правила значений `display`, `separator`, `item_mode` и других полей остаются общими проверками, но не повторяют перечень типов.

Поток зависимостей направлен в одну сторону: registry импортирует renderer-функции; валидатор читает из registry сведения о типе и разрешённых ключах; генератор вызывает `render_html` из записи. Renderer-функции принимают нормализованные данные и возвращают HTML, не импортируют CLI, registry или validator. Поэтому импорт валидатора → registry → renderer не образует цикл. Неизвестный параметр и ошибочное значение должны по-прежнему формировать ошибку с точным JSON path, например `back[1].display.limit`.

Тема не зашивается в смысл компонента: renderer использует стабильные классы вроде `anki-component--...`, а Editorial CSS задаёт их внешний вид. Общие визуальные элементы оформляются общими helpers и CSS, не копируются по renderer’ам.

Позднее `rich_content` можно добавить как нерепитабельный renderer целого поля: запись в registry, проверка типа/поля, HTML-оболочка с нейтральным компонентным классом и CSS темы. Он должен пропускать штатное содержимое поля через возможности Anki-шаблона и не делить его на части. Отображение `[sound:...]`, картинок и других штатных элементов остаётся ответственностью Anki/WebView. Core не загружает, не копирует, не переносит и не анализирует медиа; не требуется ни repeatable runtime, ни отдельная медиа-абстракция. Решение о точном механизме безопасного вывода поля принимается при реализации, с проверкой Anki-семантики; этот план не утверждает её заранее.

## 6. Зависимости модулей

```mermaid
flowchart TD
  CLI[cli.py] --> Config[config validators]
  CLI --> Dispatch[mode generators]
  Config --> Registry[static component registry]
  Dispatch --> Registry
  Registry --> Renderers[component renderer functions]
  Dispatch --> Custom[Custom HTML generator]
  Renderers --> HTML[rendering helpers]
  Custom --> HTML
  Dispatch --> Runtime[runtime bundle loader]
  Custom --> Runtime
  Runtime --> Assets[packaged CSS and JS assets]
  Dispatch --> Package[packaging and file writer]
  Custom --> Package
```

Зависимость направлена внутрь: validators читают метаданные registry, registry ссылается на renderer-функции, а renderer-функции не импортируют validator или CLI. Так нет обратной зависимости и циклического импорта. Ни renderers, ни validators не импортируют файловый writer или пользовательский config-файл. `packaging` не знает, какой компонент создал markup. Runtime loader читает только ресурсы пакета; пользовательские пути Custom HTML читаются отдельным loader’ом относительно JSON-файла.

## 7. CSS, JavaScript и их загрузка

### CSS

Перенести текущий `COMPONENT_EDITORIAL_CSS` без редизайна в пять тематических исходников в фиксированном порядке: base → components → repeatable → responsive → night mode. Деление ориентируется на существующие блоки ответственности, а не на один файл на selector. На первом этапе допустимы меньшее число файлов, если перенос не требует искусственных зависимостей между CSS-секциями; итоговый порядок должен быть единым и явным.

`themes/editorial/__init__.py` не нужен. Loader читает ресурсы по заданному tuple-порядку и соединяет newline. Результат `styling.css` должен совпасть с прежним CSS byte-for-byte (включая финальный newline), пока нет отдельно принятого изменения дизайна.

### JavaScript

Хранить три текущих runtime-части как самостоятельные файлы: bootstrap, interactions, repeatable. Builder собирает лишь нужные части в неизменном порядке:

1. `bootstrap.js` — одноразовая привязка handlers.
2. `interactions.js` — Component Interaction Layer, когда он нужен.
3. `repeatable.js` — только когда Front/Back или Custom HTML содержит opted-in repeatable list.
4. Пользовательский JavaScript, экранированный для безопасного inline script, если включён.
5. JSON-конфигурация Interaction Layer, если задана.

Встраивание в Front/Back и генерация отдельного `javascript.js` используют один и тот же builder, чтобы байты не расходились. `javascript.js` не добавляется для term-only/no-script конфигураций. При переносе сначала сохранить текущую политику: список сейчас приводит к подключению bootstrap/interaction runtime вместе с renderer; оптимизировать состав runtime можно только отдельным поведенчески проверенным шагом.

### Доступ к package data

Использовать `importlib.resources.files("anki_template_generator").joinpath(...)` для CSS/JS. Читать ресурс через `read_text(encoding="utf-8")` у `Traversable` и не строить путь от `Path.cwd()`, `__file__` или каталога запуска. Такой путь поддерживает обычную setuptools-установку и запуск CLI из любой текущей директории; если проект когда-либо начнёт устанавливать zip-import формат, это тоже не потребует извлечения временных файлов.

Пользовательские ресурсы Custom HTML — другая категория: они остаются путями относительно `template.json`, разрешаются через `Path(config_path).parent`, проверяются на абсолютный путь и читаются UTF-8. Их нельзя искать в package resources.

## 8. Python Packaging и CLI совместимость

Перейти на пакет `src/anki_template_generator/` и обновить setuptools-настройки в `pyproject.toml`: объявить package discovery с `package-dir = {"" = "src"}` и включение `assets/**/*.css`/`assets/**/*.js` как package data. Предпочтителен явный `include-package-data`/`package-data` контракт, проверенный по wheel, а не надежда на editable install. Build backend и runtime dependencies остаются прежними; `importlib.resources` входит в Python 3.11.

Обновить console script на `anki_template_generator.cli:main`. `anki_template_generator/__main__.py` может поддержать `python -m anki_template_generator`, но это дополнительный удобный путь, не замена установленному console script.

Оставить корневой `generator.py` переходным wrapper’ом:

- `python3 generator.py ...` продолжает работать из clone;
- `main` делегирует новому CLI;
- старые тестовые импорты временно реэкспортируются;
- установленная команда и запуск из другой директории используют пакет и packaged resources, не ожидая наличия репозитория рядом.

Для source checkout wrapper может импортировать пакет из `src` только если проект уже установлен editable; чтобы сохранить нынешний запуск без установки, предпочтителен минимальный bootstrap, добавляющий `<repo>/src` к `sys.path`, затем делегирующий `anki_template_generator.cli`. Он должен быть изолирован в wrapper’е и покрыт CLI smoke-test’ом. Не поддерживать два независимых генератора.

## 9. Поэтапная миграция

### Этап A — Зафиксировать поведение и эталоны

**Создать:** baseline test helpers/фикстуры, при необходимости отдельный каталог `tests/fixtures/baseline/` или hashes/manifest для generated bundle.

**Изменить:** сначала только тесты и, если нужно, `docs/TESTING.md`; production code не перемещать.

**Зафиксировать:** режимы Component/Custom HTML; каждый display mode и legacy attribute; `FrontSide` в Custom HTML; conditional fields; отсутствие JS для term-only; состав/порядок JS; инструкции и выходные имена; output с пользовательским JS; ошибки/предупреждения CLI. Эталонный пакет генерируется текущей версией в `/tmp`, а проверочные фикстуры сохраняются отдельно от изменяемого live output.

**Тесты:** текущий `python3 -m unittest -v`; CLI `--help`; generation обоих режимов во временный output; сравнение байтов с baseline; тест отсутствующего JS для term-only; Node checks, если Node установлен.

**Риски:** тестовые snapshots могут зафиксировать случайные нестабильные значения; сравнивать только output без временных путей и случайных данных.

**Готово, когда:** зафиксирован reproducible baseline, полный текущий suite проходит, ручная Anki-проверка имеет записанный статус (не считать её выполненной автоматически).

### Этап B — Извлечь CSS и JavaScript

Этап начинается с минимального импортируемого package skeleton: создать `src/anki_template_generator/__init__.py` и необходимые `__init__.py` для модулей, которые понадобятся loader’у. До переноса ресурсов корневой `generator.py` получает короткий bootstrap, который добавляет путь `<каталог generator.py>/src` в `sys.path`, чтобы текущая реализация могла импортировать package resource loader. Сама генерация пока остаётся в `generator.py`; передавать её второму, независимому entry point не нужно. Bootstrap находит source tree относительно `__file__`, а не `Path.cwd()`; package assets далее всегда читает `importlib.resources`.

**Создать:** на старте этапа — минимальный `src/anki_template_generator/` skeleton; затем `assets/themes/editorial/*.css`, `assets/runtime/*.js` и простой `runtime/resources.py` или loader в `runtime/bundle.py`.

**Изменить:** `generator.py` сохраняет единственную реализацию генерации на этом этапе, но получает временный bootstrap и заменяет большие строковые константы чтением ресурсов. Не создавать альтернативный генератор или второй путь сборки. Полный setuptools package discovery, wheel metadata и installed console script не настраиваются здесь — они остаются на этапе D.

**Перемещаемые блоки:** CSS из `COMPONENT_EDITORIAL_CSS`; bootstrap, Interaction Layer и Repeatable Renderer из соответствующих констант. JS order явно задаётся tuple’ом, CSS order — отдельно.

**Промежуточные проверки:**

1. После создания skeleton и bootstrap, до перемещения assets: импорт `anki_template_generator` из wrapper’а и `python3 generator.py --help`; из другого CWD вызвать `python3 <absolute-repo-path>/generator.py --help`, чтобы подтвердить, что bootstrap использует каталог скрипта, а не CWD. Функциональный output на этой точке остаётся прежним.
2. После переноса CSS/JS: через loader прочитать каждый asset с помощью `importlib.resources`; сгенерировать оба режима как `python3 <absolute-repo-path>/generator.py generate <absolute-config-path> --output <temporary-output>` как из корня, так и из другого CWD; сравнить output с этапом A побайтно. Проверить относительные ресурсы Custom HTML относительно его config.
3. В конце этапа: полный текущий unit suite; сравнение CSS, HTML, inline scripts и общего `javascript.js` с baseline; `node --check` и имеющиеся JS smoke-тесты; проверить, что term-only не получает script, а Custom HTML без списка не получает renderer.

**Риски:** новые line endings/BOM/final newline, неправильный порядок JS, случайное добавление runtime там, где его прежде не было, различие bundled JS и inline JS, bootstrap, зависящий от CWD, или ошибочное предположение, что локальная importability уже означает корректную wheel-настройку.

**Готово, когда:** package skeleton доступен через временный bootstrap; assets читаются через `importlib.resources`; старый CLI работает из корня и другого CWD; bundle и шаблоны совпадают с baseline байт-в-байт. Wheel/installed CLI ещё не является критерием этого этапа.

### Этап C — Разделить Python Core

**Создать:** `config/`, `components/`, `component_mode/`, `custom_html/`, `rendering/`, `runtime/`, `packaging.py`, `cli.py`; `__init__.py` для импортируемых пакетов.

**Изменить:** `generator.py` становится compatibility wrapper. `test_generator.py` остаётся на месте на протяжении основной миграции.

**Перемещаемые функции:** primitives/validators в `config`; custom HTML parse/validation/resource functions в `custom_html`; component config validator в `config/component.py`; рендереры и static registry в `components`; orchestration двух режимов в mode generators; inline JS в `rendering/scripts.py`; file writer в packaging; argparse в CLI. Не менять их алгоритмы одновременно с переносом.

**Тесты:** сначала существующие прямые imports проходят через compatibility re-exports; затем добавить модульные тесты на нормализованные конфиги и renderer contract, не удаляя покрытие end-to-end. Сравнение baseline bundles остаётся обязательным для каждого перемещённого пути.

**Риски:** циклические импорты между validator/renderer/packaging; различия относительных imports; изменение ошибок/порядка полей; случайный разрыв прямых импортов тестов; изменение traceback/error output CLI.

**Готово, когда:** `generator.py` содержит только bootstrap и делегацию/re-export; mode generators не импортируют CLI; оба режима генерируют тот же результат, что baseline.

### Этап D — Перевести Packaging и проверить установленный CLI

**Создать:** `src/anki_template_generator/__main__.py`, если включён запуск через `-m`; smoke-test helper для изолированной установки.

**Изменить:** `pyproject.toml` (package discovery, `src` layout, package data, console script); `README.md` (установленная команда и сохранённый локальный способ); возможно `.gitignore` только если build artifacts требуют игнорирования и правило действительно нужно.

Этап D завершает пакетную установку, начатую минимальным skeleton на этапе B: bootstrap остаётся только локальным compatibility wrapper’ом для исходного репозитория; installed CLI импортирует тот же пакет. Единственный runtime loader для CSS/JS остаётся на `importlib.resources`, а не на путях от рабочего каталога.

**Тесты:** собрать wheel без новых runtime dependencies; проверить wheel contents на наличие всего CSS/JS; установить wheel в временное venv; из чужого CWD вызвать установленный CLI на абсолютном config path и на Custom HTML config с относительными пользовательскими ресурсами; проверить выходные файлы и отсутствие зависимости от repo checkout. Отдельно проверить `python3 generator.py ...` из корня и установленный console script.

**Риски:** package data не попала в wheel, wrapper случайно импортирует checkout вместо установленного пакета, разные разрешения путей config/output, editable install скрывает проблему wheel.

**Готово, когда:** wheel содержит assets; установленная команда работает вне репозитория; старый запуск работает; output совпадает с baseline; зависимости не добавились.

### Этап E — Документация и принятые решения

**Создать:** ADR только по действительно принятому решению о package layout/resource loading/compatibility, например один компактный ADR, если архитектурный выбор не следует очевидно из кода.

**Изменить:** `docs/ARCHITECTURE.md`, `docs/STATUS.md`, `docs/TESTING.md`, `README.md`, `AGENTS.md` — последнюю только для замены устаревших ограничений по структуре, сохранив правила небольших изменений и scope. `docs/PRODUCT.md` обновлять только если изменились продуктовые границы (в этом плане они не меняются).

**Тесты/проверки:** сверка каждого утверждения с кодом, командами сборки и фактическими проверками; `git diff --check`; полный unit suite.

**Риски:** записать архитектурный план как уже принятое решение, заявить неподтверждённый Anki-клиент QA или описать package/install поведение, которое не проверено.

**Готово, когда:** документация отделяет реализованное от планов, описывает CLI/assets/модули и manual Anki QA, а ADR отражает только решения, принятые владельцем проекта.

## 10. Стратегия тестирования и совместимости

- Сохранить существующий `test_generator.py` как регрессионный набор; это не только CLI suite, он выполняет JS в Node и напрямую использует runtime-строки и внутренние функции.
- Сначала расширять наблюдаемые bundle/snapshot проверки, после переноса — добавлять небольшие тесты модулей по ответственности. Не переписывать все тесты в одном шаге.
- Для output сравнивать содержимое каждого генерируемого файла, условное присутствие `javascript.js`, порядок runtime и `INSTALL.txt`; временный абсолютный output path не должен попадать в bundle.
- Для CLI проверять legacy `python3 generator.py`, `anki-template-generator` из installed wheel и, если добавлен, `python -m anki_template_generator`.
- Для package data проверять именно wheel, не ограничиваться editable install. Проверять запуск из CWD, не содержащего repository.
- Синтаксис JS проверять Node при наличии; тесты взаимодействий не заменяют Anki WebView QA.
- Клиентская проверка в Anki отдельно подтверждает Front/Back, Custom HTML `FrontSide`, Night Mode, узкие экраны, шаги списка, keyboard actions и AnkiMobile actions. Записывать версию Anki и ОС. Визуальный baseline не объявлять принятым до проверки в клиенте.
- Во время миграции не перегенерировать `examples/generated/` поверх пользовательских файлов без отдельной задачи. Сначала сравнить в `/tmp`, потом обновлять пример намеренно и review’ить diff.

## 11. Риски и общие критерии завершения

### Основные риски

- Побайтовое несовпадение CSS/HTML/JS из-за разделения строк, newline или escaping.
- Нарушение согласованности inline script и отдельного JS bundle.
- Потеря условного включения runtime или исторической поддержки конфигурационных полей.
- Случайные зависимости между `config`, component renderer и file writer, приводящие к циклическим imports.
- Несовпадение editable install с wheel из-за отсутствующих package data.
- Преждевременное удаление внутренних имён, используемых тестами/пользователями.
- Принятие архитектурного предложения за реализованный API или новой архитектуры за разрешение расширять продукт.
- Отсутствие Anki-client визуального QA после чисто статического/Node прогона.

### Общие критерии завершения

1. Из исходников Python удалены большие встроенные CSS/JS блоки; ресурсные файлы включены в wheel.
2. Компонент, тема, runtime и packaging имеют указанные и направленные внутрь границы.
3. Из корня работает старый `python3 generator.py`; установленный CLI работает вне CWD репозитория.
4. Сохраняются Component Mode, Custom HTML Mode, существующие JSON-конфиги, HTML/JS runtime поведение, файл output и отсутствие runtime dependencies.
5. Полный suite, Node syntax/integration checks, wheel smoke tests и output baseline сравнения проходят.
6. Anki-клиент QA отмечен отдельно с реальным результатом, не выводится из unit tests.
7. В `AGENTS.md` и документации описана фактическая структура; ADR добавлены только для утверждённых решений.

## Что сознательно не входит в эту миграцию

- `rich_content` не реализуется сейчас; он лишь учтён как будущий нерепитабельный renderer целого Anki-поля.
- Генератор не загружает, не переносит, не преобразует и не анализирует изображения, аудио или другие медиафайлы. Штатный рендер таких элементов остаётся на стороне Anki.
- Визуальное поведение существующих компонентов, Editorial Theme, размеры/расположение элементов карточек и интерактивность не меняются в рамках рефакторинга.
- Не добавляются генерация карточного содержимого, импорт заметок, колоды/APKG/TSV, новые runtime dependencies, plugin API, сервер или GUI.
- Визуальные проверки и продуктовые улучшения не являются критериями модульной миграции.
