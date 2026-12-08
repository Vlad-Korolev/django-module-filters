# django_modules/filters/apps.py
"""AppConfig расширения фильтров."""

from django.apps import AppConfig


class FiltersExtensionConfig(AppConfig):
    """Расширение: унифицированные фильтры."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "django_modules.filters"
    verbose_name = "Фильтры"
