# django_modules/filters/config.py
"""Конфигурация фильтров: FilterChoice, Filter, FiltersConfig."""

from dataclasses import dataclass, field
from typing import Any, Callable, Optional

# Допустимые типы фильтров.
FILTER_TYPES = {"checkbox", "radio", "select", "search"}

# Допустимые стратегии пустого родителя в каскаде.
EMPTY_PARENT_BEHAVIORS = {"all", "none", "hint"}


@dataclass
class FilterChoice:
    """Один вариант выбора фильтра."""

    value: str
    label: str
    selected: bool = False
    icon: str = ""

    def as_dict(self) -> dict:
        return {
            "value": self.value,
            "label": self.label,
            "selected": self.selected,
            "icon": self.icon,
        }


@dataclass
class Filter:
    """
    Декларация одного фильтра.

    `apply` — обязателен. Получает (qs, values, request), возвращает QuerySet.
    `choices` / `choices_provider` — взаимоисключающе (для фильтров-выборов).
    `search`-фильтр не требует choices.
    """

    name: str
    label: str
    type: str
    apply: Callable[[Any, list[str], Any], Any]

    choices: list = field(default_factory=list)
    choices_provider: Optional[Callable[[Any, dict[str, list[str]]], list[FilterChoice]]] = None

    depends_on: list[str] = field(default_factory=list)
    empty_parent_behavior: str = "all"

    url_param: str = ""
    icon: str = ""
    placeholder: str = ""
    empty_label: str = ""
    searchable: bool = False
    multiple: bool | None = None
    """Несколько значений. ``None`` — включить для ``type="checkbox"``."""
    select_url: str = ""

    # Заполняется FiltersConfig.__post_init__.
    has_dependents: bool = field(default=False, init=False)

    def __post_init__(self) -> None:
        """Для checkbox множественный выбор включён по умолчанию."""
        if self.multiple is None:
            self.multiple = self.type == "checkbox"

    @property
    def url_key(self) -> str:
        """Имя параметра в URL: `url_param` или `f_<name>`."""
        return self.url_param or f"f_{self.name}"

    @property
    def is_in_offcanvas(self) -> bool:
        """Рендерится ли фильтр в offcanvas (только `f_*`)."""
        return self.url_key.startswith("f_")

    @property
    def is_in_active(self) -> bool:
        """Показывается ли фильтр в активных бейджах."""
        return self.is_in_offcanvas

    def as_dict(self) -> dict:
        return {
            "name": self.name,
            "label": self.label,
            "type": self.type,
            "choices": [c.as_dict() if isinstance(c, FilterChoice) else {"value": c[0], "label": c[1], "selected": False, "icon": ""} for c in self.choices],
            "depends_on": list(self.depends_on),
            "empty_parent_behavior": self.empty_parent_behavior,
            "url_key": self.url_key,
            "icon": self.icon,
            "placeholder": self.placeholder,
            "empty_label": self.empty_label,
            "searchable": self.searchable,
            "multiple": self.multiple,
            "select_url": self.select_url,
            "has_dependents": self.has_dependents,
        }


@dataclass
class FiltersConfig:
    """Набор фильтров страницы."""

    filters: list[Filter] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._validate()
        self._build_dependents_graph()

    # ── Валидация ────────────────────────────────────────────────

    def _validate(self) -> None:
        names = [f.name for f in self.filters]

        if len(names) != len(set(names)):
            raise ValueError(f"FiltersConfig: имена фильтров должны быть уникальны: {names}")

        for f in self.filters:
            if f.type not in FILTER_TYPES:
                raise ValueError(f"FiltersConfig: неизвестный type '{f.type}' у фильтра '{f.name}'")

            if f.apply is None or not callable(f.apply):
                raise ValueError(f"FiltersConfig: у фильтра '{f.name}' обязателен callable apply")

            # choices/choices_provider — только для фильтров-выборов.
            if f.type != "search":
                if not f.choices and f.choices_provider is None:
                    raise ValueError(f"FiltersConfig: у фильтра '{f.name}' нужен choices или choices_provider")
                if f.choices and f.choices_provider is not None:
                    raise ValueError(f"FiltersConfig: у фильтра '{f.name}' choices и choices_provider взаимоисключающи")

            if f.empty_parent_behavior not in EMPTY_PARENT_BEHAVIORS:
                raise ValueError(f"FiltersConfig: неизвестный empty_parent_behavior '{f.empty_parent_behavior}' у фильтра '{f.name}'")

            if f.url_param and f.url_param != "q":
                raise ValueError(f"FiltersConfig: url_param допустим только 'q' (у фильтра '{f.name}')")

            if f.url_param == "q" and f.type != "search":
                raise ValueError(f"FiltersConfig: url_param='q' допустим только для type='search' (у фильтра '{f.name}')")

            for parent in f.depends_on:
                if parent not in names:
                    raise ValueError(f"FiltersConfig: фильтр '{f.name}' зависит от несуществующего '{parent}'")

        self._validate_no_cycles()

    def _validate_no_cycles(self) -> None:
        """Проверка отсутствия циклов в depends_on (DFS)."""
        by_name = {f.name: f for f in self.filters}
        WHITE, GRAY, BLACK = 0, 1, 2
        color = {name: WHITE for name in by_name}

        def visit(name: str) -> None:
            color[name] = GRAY
            for parent in by_name[name].depends_on:
                if color[parent] == GRAY:
                    raise ValueError(f"FiltersConfig: цикл в depends_on через '{parent}'")
                if color[parent] == WHITE:
                    visit(parent)
            color[name] = BLACK

        for name in by_name:
            if color[name] == WHITE:
                visit(name)

    def _build_dependents_graph(self) -> None:
        """Заполняет has_dependents у каждого фильтра."""
        dependents: dict[str, list[str]] = {f.name: [] for f in self.filters}
        for f in self.filters:
            for parent in f.depends_on:
                dependents[parent].append(f.name)

        for f in self.filters:
            f.has_dependents = bool(dependents[f.name])

    # ── Публичные методы ─────────────────────────────────────────

    def get_filter(self, name: str) -> Optional[Filter]:
        for f in self.filters:
            if f.name == name:
                return f
        return None

    def has_dependents(self, name: str) -> bool:
        f = self.get_filter(name)
        return bool(f and f.has_dependents)

    def topological_order(self) -> list[str]:
        """Имена фильтров в топологическом порядке (родители раньше детей)."""
        by_name = {f.name: f for f in self.filters}
        visited: set[str] = set()
        result: list[str] = []

        def visit(name: str) -> None:
            if name in visited:
                return
            for parent in by_name[name].depends_on:
                visit(parent)
            visited.add(name)
            result.append(name)

        for f in self.filters:
            visit(f.name)
        return result

    def descendants(self, name: str) -> list[str]:
        """Потомки фильтра в топологическом порядке (без самого `name`)."""
        dependents: dict[str, list[str]] = {f.name: [] for f in self.filters}
        for f in self.filters:
            for parent in f.depends_on:
                dependents[parent].append(f.name)

        result: list[str] = []
        stack = list(dependents.get(name, []))
        seen: set[str] = set()

        while stack:
            current = stack.pop(0)
            if current in seen:
                continue
            seen.add(current)
            result.append(current)
            stack.extend(dependents.get(current, []))

        # Упорядочить по топосорту.
        order = {n: i for i, n in enumerate(self.topological_order())}
        return sorted(result, key=lambda n: order.get(n, 0))

    def resolve(self, get_params, request=None):
        """Собирает ResolvedFilters из GET-параметров."""
        from .resolved import ResolvedFilters

        return ResolvedFilters.from_get(self, get_params, request)
