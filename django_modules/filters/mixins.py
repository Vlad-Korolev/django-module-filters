# django_modules/filters/mixins.py
"""FilterMixin — диспетчер фильтров и точка применения."""

from django.http import HttpResponse, HttpResponseBadRequest
from django.template.response import TemplateResponse

from .config import FiltersConfig


class FilterMixin:
    """
    Миксин для вьюх с фильтрами.

    Приложение задаёт:

    * ``filter_config`` — ``FiltersConfig`` (атрибут класса или
      переопределённый ``get_filter_config()``);
    * ``results_target`` — селектор контейнера результатов;
    * ``filters_indicator`` — селектор спиннера HTMX;
    * ``filters_include`` — селекторы полей, которые участвуют в запросе.

    Вьюха в ``get()`` вызывает::

        if response := self.handle_filters(request):
            return response
        resolved = self.resolve_filters()
        ...
        context = self.get_filters_context(resolved)

    Для обычного рендера страницы ``get_filters_context()`` добавляет к
    ``resolved.context()`` параметры ``page_url``, ``results_target``,
    ``filters_indicator`` и ``filters_include``.
    """

    filter_config: FiltersConfig = FiltersConfig()
    results_target: str = "#list-container"
    filters_indicator: str = "#list-loader"
    filters_include: str = "input[name=q], #filters-form, #sort-field"

    def get_filter_config(self) -> FiltersConfig:
        """Override для динамического конфига."""
        return self.filter_config

    def get_results_target(self) -> str:
        """Override для динамического target."""
        return self.results_target

    def get_filters_context(self, resolved) -> dict:
        """Контекст шаблонов фильтров: данные + настройки HTMX вьюхи."""
        return resolved.context() | {
            "results_target": self.get_results_target(),
            "page_url": self.request.path,
            "filters_indicator": self.filters_indicator,
            "filters_include": self.filters_include,
        }

    def resolve_filters(self):
        """Резолвит фильтры из текущего GET. Один вызов на запрос."""
        return self.get_filter_config().resolve(self.request.GET, self.request)

    def apply_filters(self, qs, resolved):
        """Применяет resolved к QuerySet."""
        return resolved.apply(qs)

    # ── Диспетчер ────────────────────────────────────────────────

    def handle_filters(self, request) -> HttpResponse | None:
        """
        Обрабатывает ``?render=filters`` и ``?render=filters&changed=<name>``.

        Возвращает HttpResponse или None (обычный запрос).
        """
        render = request.GET.get("render")
        if render != "filters":
            return None

        config = self.get_filter_config()
        changed = request.GET.get("changed")

        # ?render=filters&changed=<name> — каскад.
        if changed:
            if config.get_filter(changed) is None:
                return HttpResponseBadRequest(f"Неизвестный фильтр: {changed}")

            resolved = config.resolve(request.GET, request)
            data = resolved.render_group(changed)

            response = TemplateResponse(
                request,
                "filters/components/changed-oob.html",
                {
                    "groups": data["groups"],
                    "hints": data["hints"],
                    "active_badges": data["active_badges"],
                    "results_target": self.get_results_target(),
                    "page_url": request.path,
                    "filters_indicator": self.filters_indicator,
                    "filters_include": self.filters_include,
                },
            )
            response["HX-Reswap"] = "none"
            return response

        # ?render=filters — первая загрузка offcanvas-body.
        resolved = config.resolve(request.GET, request)
        return TemplateResponse(
            request, "filters/components/container.html", self.get_filters_context(resolved)
        )
