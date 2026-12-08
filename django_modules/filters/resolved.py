# django_modules/filters/resolved.py
"""ResolvedFilters — разрешённый набор фильтров (после resolve)."""

from dataclasses import dataclass, field, replace
from typing import Any, Optional

from .config import Filter, FilterChoice, FiltersConfig


@dataclass
class ResolvedFilters:
    """Результат resolve: selected, choices, hints."""

    config: FiltersConfig
    selected: dict[str, list[str]]
    request: Optional[Any] = None
    hints: dict[str, str] = field(default_factory=dict)
    _choices_cache: dict[str, list[FilterChoice]] = field(default_factory=dict)

    @classmethod
    def from_get(cls, config: FiltersConfig, get_params, request=None) -> "ResolvedFilters":
        selected: dict[str, list[str]] = {}
        hints: dict[str, str] = {}
        choices_cache: dict[str, list[FilterChoice]] = {}

        for name in config.topological_order():
            f = config.get_filter(name)
            if hasattr(get_params, "getlist"):
                raw = [v for v in get_params.getlist(f.url_key) if v != ""]
            else:
                value = get_params.get(f.url_key, [])
                if isinstance(value, (list, tuple)):
                    raw = [v for v in value if v != ""]
                else:
                    raw = [value] if value not in ("", None) else []

            if f.depends_on and not any(selected.get(p) for p in f.depends_on):
                if f.empty_parent_behavior == "none":
                    raw = []
                elif f.empty_parent_behavior == "hint":
                    raw = []
                    hints[name] = f"Сначала выберите: {', '.join(f.depends_on)}"

            if f.choices_provider is not None:
                choices = f.choices_provider(request, selected)
            else:
                choices = [c if isinstance(c, FilterChoice) else FilterChoice(value=c[0], label=c[1]) for c in f.choices]

            # Отбраковка по choices — только для фильтров-выборов.
            if f.type != "search":
                valid = {c.value for c in choices}
                raw = [v for v in raw if v in valid]

            raw_set = set(raw)
            choices = [FilterChoice(value=c.value, label=c.label, selected=c.value in raw_set, icon=c.icon) for c in choices]

            selected[name] = raw
            choices_cache[name] = choices

        return cls(
            config=config,
            selected=selected,
            request=request,
            hints=hints,
            _choices_cache=choices_cache,
        )

    def get_choices(self, name: str) -> list[FilterChoice]:
        return self._choices_cache.get(name, [])

    def get_filter(self, name: str) -> Optional[Filter]:
        return self.config.get_filter(name)

    def active_badges(self) -> list[dict]:
        badges: list[dict] = []
        for name in self.config.topological_order():
            f = self.config.get_filter(name)
            if not f.is_in_active:
                continue
            values = self.selected.get(name, [])
            if not values:
                continue
            labels = []
            for v in values:
                choice = next((c for c in self.get_choices(name) if c.value == v), None)
                labels.append(choice.label if choice else v)
            badges.append({"name": name, "label": f.label, "values": labels})
        return badges

    def apply(self, qs):
        from .apply import apply_filters

        return apply_filters(qs, self)

    def context(self) -> dict:
        filters = []
        for name in self.config.topological_order():
            f = self.config.get_filter(name)
            if not f.is_in_offcanvas:
                continue
            filters.append(replace(f, choices=self.get_choices(name)))

        return {
            "filters": filters,
            "selected": self.selected,
            "active_badges": self.active_badges(),
            "hints": self.hints,
        }

    def render_group(self, name: str) -> dict:
        f = self.config.get_filter(name)
        if f is None:
            return {}

        names = [name] + self.config.descendants(name)
        groups = [replace(self.config.get_filter(n), choices=self.get_choices(n)) for n in names]

        return {
            "groups": groups,
            "hints": self.hints,
            "active_badges": self.active_badges(),
        }
