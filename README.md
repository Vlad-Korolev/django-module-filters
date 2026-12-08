# filters — фильтры страниц поиска и списков


> Самостоятельный пакет и отдельный git-репозиторий. Remote-select опционально использует модуль `selects`.

Унифицированная механика фильтров: фильтр объявляется одной строкой в
`FiltersConfig`, а offcanvas, группы, каскад, активные бейджи и URL-параметры
рендерятся расширением.

Модуль не знает о домене: единственная точка применения — `Filter.apply`,
которая получает `QuerySet` и возвращает `QuerySet`.

## Возможности

- Типы фильтров: `checkbox` (множественный), `radio`, `select`, `search`.
- `Filter.apply` — обязательный callable `(qs, values, request) -> QuerySet`.
- Каскад через `depends_on` и `choices_provider`.
- Отбраковка невалидных значений в `resolve`, безопасный `apply`.
- Активные бейджи и клиентский поиск внутри группы.
- Remote-select для больших справочников (интеграция с `django_modules.selects`).
- Частичная HTMX-перерисовка группы при каскаде (`?render=filters&changed=...`).
- Шаблоны только `blocks/` и `components/`, без `pages/`.

## Состав

```text
django_modules/filters/
├── config.py             # Filter, FilterChoice, FiltersConfig
├── resolved.py           # ResolvedFilters
├── apply.py              # apply_filter, apply_filters
├── mixins.py             # FilterMixin
├── templatetags/filter_tags.py
├── templates/filters/
│   ├── components/{container,group,active,changed-oob,offcanvas}.html
│   └── blocks/{empty,loader}.html, blocks/types/{checkbox,radio,select,search}.html
└── static/filters/
    ├── css/filters.css
    └── js/{badges,group_actions,group_nav,group_search,offcanvas_close,reset}.js
```

## Установка

Установка из публичного git-репозитория (тег `v1.0.1`):

```bash
pip install "django-module-filters @ git+https://github.com/Vlad-Korolev/django-module-filters.git@v1.0.1"
```

Пакет самодостаточен: локальная папка и остальные модули не нужны.

```python
INSTALLED_APPS += ["django_modules.filters"]
```

Ресурсы (подключаются в `base.html` проекта):

```django
<link href="{% static 'filters/css/filters.css' %}" rel="stylesheet">

<script src="{% static 'filters/js/badges.js' %}" defer></script>
<script src="{% static 'filters/js/group_nav.js' %}" defer></script>
<script src="{% static 'filters/js/group_actions.js' %}" defer></script>
<script src="{% static 'filters/js/group_search.js' %}" defer></script>
<script src="{% static 'filters/js/offcanvas_close.js' %}" defer></script>
<script src="{% static 'filters/js/reset.js' %}" defer></script>
```

Требуются Bootstrap 5.3, HTMX 1.9+ и CSS-класс `.htmx-indicator`
(стандартные стили HTMX или свои). Для Tom Select дополнительно см.
[`selects`](https://github.com/Vlad-Korolev/django-module-selects).

## Быстрый старт

```python
from django_modules.filters import Filter, FilterChoice, FiltersConfig, FilterMixin

class PrefixSearchView(FilterMixin, ListView):
    filter_config = FiltersConfig(filters=[
        Filter(
            name="status",
            label="Статус",
            type="checkbox",
            choices=[("free", "Свободен"), ("used", "Занят")],
            icon="bi-circle",
            apply=lambda qs, values, request: qs.filter(status__in=values),
        ),
        Filter(
            name="q",
            label="Поиск",
            type="search",
            url_param="q",
            placeholder="Имя или адрес…",
            apply=lambda qs, values, request: qs.filter(name__icontains=values[0]),
        ),
    ])
    results_target = "#list-container"
    filters_indicator = "#list-loader"

    def get(self, request, *args, **kwargs):
        if response := self.handle_filters(request):
            return response
        resolved = self.resolve_filters()
        qs = self.apply_filters(Prefix.objects.all(), resolved)
        return render(request, "prefixes/list.html", {
            **self.get_filters_context(resolved),
            "items": qs,
        })
```

`get_filters_context(resolved)` возвращает `resolved.context()` плюс
`page_url`, `results_target`, `filters_indicator`, `filters_include`.

## Шаблоны страницы

Offcanvas — один раз на страницу (например, в `base.html` или в списке):

```django
{% include "filters/components/offcanvas.html" with title="Фильтры" %}
```

Активные бейджи — там, где они должны быть видны (тулбар списка):

```django
{% include "filters/components/active.html" with active_badges=active_badges %}
```

`container.html` рендерится автоматически при `?render=filters`; вручную его
вставлять не нужно.

### Обязательные id

| id | Назначение |
|---|---|
| `filters-offcanvas` | Bootstrap offcanvas, `group_nav.js` |
| `filters-offcanvas-body` | target для `?render=filters` |
| `filters-form` | форма фильтров (рендерит `container.html`) |
| `filters-content` | обёртка формы, OOB-цель |
| `filters-badges-container` | опциональные бейджи-якоря (`badges.js`) |
| `active-filters` | бейджи выбранных фильтров |

`filters/components/offcanvas.html` уже содержит нужную обёртку. Если вы
собираете её сами, повторите контракт из шаблона.

## Параметры запроса

- `?render=filters` — первая загрузка offcanvas → `container.html`.
- `?render=filters&changed=<name>` — каскад: группа + потомки (OOB) +
  `active.html` (OOB), ответ с `HX-Reswap: none`.
- `f_<name>` — параметры фильтров; `q` — свободный поиск (вне offcanvas).

## Жизненный цикл

1. `resolve()` — один раз на запрос:
   - топосорт по `depends_on`;
   - `choices` из `choices` или `choices_provider(request, selected)`;
   - отбраковка невалидных значений (кроме `type="search"`);
   - `FilterChoice.selected` на клонах.
2. `apply(qs)` — плоский цикл по фильтрам (AND).
3. `context()` — `filters`, `selected`, `active_badges`, `hints`.
4. `render_group(name)` — группа и потомки в топосорте (каскад).

## API `Filter`

| Поле | По умолчанию | Назначение |
|---|---|---|
| `name` | — | Уникальное имя, ключ в `selected` |
| `label` | — | Заголовок группы |
| `type` | — | `checkbox`, `radio`, `select`, `search` |
| `apply` | — | **Обязателен**: `(qs, values, request) -> QuerySet` |
| `choices` | `[]` | Статический источник `[(value, label)]` или `FilterChoice` |
| `choices_provider` | `None` | `(request, selected) -> list[FilterChoice]` |
| `depends_on` | `[]` | Имена родителей (каскад) |
| `empty_parent_behavior` | `"all"` | `all`, `none`, `hint` |
| `url_param` | `""` | По умолчанию `f_<name>`; `"q"` — только для `search` |
| `icon` | `""` | Bootstrap-иконка |
| `placeholder` | `""` | Placeholder для `search` |
| `empty_label` | `""` | Placeholder для `select` |
| `searchable` | `False` | Поле поиска внутри группы (если вариантов > 5) |
| `multiple` | `None` | `None` → `True` для `checkbox`, иначе `False` |
| `select_url` | `""` | Remote-select через `selects` |

`FilterChoice(value, label, selected=False, icon="")`.

## Каскад

```python
Filter(
    name="branch", label="Филиал", type="select",
    empty_label="Все филиалы",
    choices_provider=lambda r, s: [...],
    apply=lambda qs, values, request: qs.filter(branch_id__in=values),
),
Filter(
    name="building", label="Здание", type="select",
    depends_on=["branch"],
    empty_parent_behavior="hint",
    choices_provider=lambda r, s: [
        FilterChoice(str(b.pk), b.name)
        for b in Building.objects.filter(branch_id__in=s.get("branch", []))
    ],
    apply=lambda qs, values, request: qs.filter(building_id__in=values),
),
```

`has_dependents` вычисляется автоматически: `group.html` добавляет
`hx-trigger="change"` и перерисовывает группу с потомками.

## Remote-select

```python
Filter(
    name="department",
    label="Отдел",
    type="select",
    choices_provider=department_choices,
    empty_label="— выберите отдел —",
    select_url=reverse_lazy("organizations:department_options_json"),
    depends_on=["organization"],
    apply=lambda qs, values, request: qs.filter(department_id__in=values),
)
```

- значения `choices` и URL — `pk`;
- `choices_provider` нужен для selected-значения и серверного рендера;
- Tom Select сам подгружает варианты и сбрасывает дочерний список;
- endpoint удобно строить на `django_modules.selects.SelectOptionsMixin`.

## Настройки вьюхи

| Атрибут | По умолчанию | Назначение |
|---|---|---|
| `filter_config` | `FiltersConfig()` | Конфиг фильтров |
| `results_target` | `#list-container` | Контейнер результатов |
| `filters_indicator` | `#list-loader` | Спиннер HTMX |
| `filters_include` | `input[name=q], #filters-form, #sort-field` | Поля, участвующие в запросе |

Методы: `get_filter_config()`, `get_results_target()`,
`get_filters_context(resolved)`, `resolve_filters()`, `apply_filters(qs, resolved)`,
`handle_filters(request)`.

## Инварианты

1. `resolve` — один раз на запрос.
2. `selected[name]` — всегда `list`.
3. Отбраковка — в `resolve`; `apply` доверяет `selected`.
4. `Filter.choices` не мутируется — `resolve` клонирует.
5. `apply` — плоский (AND); каскад влияет только на `choices`.
6. `f_*` — в offcanvas и бейджах; `q` — вне.
7. Форма фильтров не перерисовывается при «Применить»/сортировке/пагинации.

## Чего не делать

- ❌ `field`/`lookup` вместо `apply` — только `apply`.
- ❌ `permission` на `Filter` — права проверяются на вьюхе.
- ❌ `hx-on` на форме (HTMX 1.9.10 не работает на динамических формах) —
  используйте `reset.js` и `offcanvas_close.js`.
- ❌ `hx-include="#filters-form"` в пагинаторе — дублирование, если фильтры
  уже в `page_url`.
- ❌ `search` внутри `container.html` — `q` живёт вне offcanvas.
- ❌ `empty_label` как radio `value=""` — сброс делается кнопкой.

## Тесты

```bash
pytest tests/test_filters.py
```

## Миграция из `apps.extensions`

Импорты: `apps.extensions.filters...` → `django_modules.filters...`.

Старые пути шаблонов:

| Было | Стало |
|---|---|
| `filters/container.html` | `filters/components/container.html` |
| `filters/group.html` | `filters/components/group.html` |
| `filters/active.html` | `filters/components/active.html` |
| `filters/empty.html` | `filters/blocks/empty.html` |
| `filters/oob_changed.html` | `filters/components/changed-oob.html` |
| `filters/types/*.html` | `filters/blocks/types/*.html` |

Кнопка «Сбросить» теперь работает через `data-filters-reset` и
`filters/js/reset.js`; inline-`onclick` из старых шаблонов не нужен.

## Ограничения

- Шаблоны рассчитаны на Bootstrap 5.3 и HTMX 1.9+.
- Каскад перерисовывает только группы, но не таблицу — до «Применить».
- Нет встроенной проверки прав на отдельный фильтр (осознанно).
