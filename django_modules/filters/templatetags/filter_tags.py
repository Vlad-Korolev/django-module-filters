# django_modules/filters/templatetags/filter_tags.py
"""Теги шаблонов расширения filters."""

from django import template
from django.template.loader import render_to_string

register = template.Library()


@register.simple_tag(takes_context=True)
def render_filter(context, filter, selected=None):
    """Рендерит фильтр по типу: filters/blocks/types/<type>.html."""
    template_name = f"filters/blocks/types/{filter.type}.html"
    ctx = {
        "filter": filter,
        "selected": selected or {},
        "results_target": context.get("results_target", "#list-container"),
        "page_url": context.get("page_url", ""),
        "filters_indicator": context.get("filters_indicator", "#list-loader"),
        "filters_include": context.get(
            "filters_include", "input[name=q], #filters-form, #sort-field"
        ),
    }
    return render_to_string(template_name, ctx, request=context.get("request"))


@register.simple_tag
def filter_group_id(filter):
    """HTML-id группы фильтра."""
    return f"filter-group-{filter.name}"


@register.filter
def get_item(mapping, key):
    """Безопасный доступ к dict по ключу в шаблоне."""
    if not mapping:
        return ""
    return mapping.get(key, "")
