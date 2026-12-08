# django_modules/filters/apply.py
"""Применение фильтров к QuerySet."""

from typing import Any

from .config import Filter


def apply_filter(qs: Any, filter: Filter, values: list[str], request=None) -> Any:
    """
    Применяет один фильтр к QuerySet.

    values — уже отбракованный список (после resolve), может быть пустым.
    Пустой список → фильтр не применяется.
    """
    if not values:
        return qs
    return filter.apply(qs, values, request)


def apply_filters(qs: Any, resolved) -> Any:
    """
    Применяет все фильтры из ResolvedFilters к QuerySet.

    Порядок — топологический (родители раньше детей), но для apply
    порядок не важен (AND). Используем config.filters (не topological_order),
    чтобы не зависеть от графа.
    """
    for f in resolved.config.filters:
        values = resolved.selected.get(f.name, [])
        qs = apply_filter(qs, f, values, resolved.request)
    return qs
