"""Тесты расширения filters: конфиг, resolve, apply, шаблоны и миксин."""

import pytest
from django.template.loader import render_to_string
from django.test import RequestFactory

from django_modules.filters import (
    Filter,
    FilterChoice,
    FilterMixin,
    FiltersConfig,
    ResolvedFilters,
)


def test_config_validates_unique_names():
    with pytest.raises(ValueError, match="уникальны"):
        FiltersConfig(
            filters=[
                Filter(name="a", label="A", type="radio", choices=[("1", "1")], apply=lambda q, v, r: q),
                Filter(name="a", label="B", type="radio", choices=[("1", "1")], apply=lambda q, v, r: q),
            ]
        )


def test_config_validates_type_apply_and_choices():
    with pytest.raises(ValueError, match="type"):
        FiltersConfig(
            filters=[
                Filter(
                    name="a",
                    label="A",
                    type="text",
                    choices=[("1", "1")],
                    apply=lambda q, v, r: q,
                )
            ]
        )

    with pytest.raises(ValueError, match="apply"):
        FiltersConfig(
            filters=[
                Filter(name="a", label="A", type="radio", choices=[("1", "1")], apply=None)
            ]
        )

    with pytest.raises(ValueError, match="choices"):
        FiltersConfig(
            filters=[Filter(name="a", label="A", type="radio", apply=lambda q, v, r: q)]
        )

    with pytest.raises(ValueError, match="взаимоисключающи"):
        FiltersConfig(
            filters=[
                Filter(
                    name="a",
                    label="A",
                    type="radio",
                    choices=[("1", "1")],
                    choices_provider=lambda r, s: [],
                    apply=lambda q, v, r: q,
                )
            ]
        )


def test_config_validates_cycles_and_unknown_parent():
    with pytest.raises(ValueError, match="несуществующего"):
        FiltersConfig(
            filters=[
                Filter(
                    name="a",
                    label="A",
                    type="radio",
                    choices=[("1", "1")],
                    depends_on=["b"],
                    apply=lambda q, v, r: q,
                )
            ]
        )

    with pytest.raises(ValueError, match="цикл"):
        FiltersConfig(
            filters=[
                Filter(
                    name="a",
                    label="A",
                    type="radio",
                    choices=[("1", "1")],
                    depends_on=["b"],
                    apply=lambda q, v, r: q,
                ),
                Filter(
                    name="b",
                    label="B",
                    type="radio",
                    choices=[("1", "1")],
                    depends_on=["a"],
                    apply=lambda q, v, r: q,
                ),
            ]
        )


def test_checkbox_is_multiple_by_default():
    checkbox = Filter(
        name="status",
        label="Статус",
        type="checkbox",
        choices=[("1", "Активен")],
        apply=lambda q, v, r: q,
    )
    radio = Filter(
        name="kind",
        label="Тип",
        type="radio",
        choices=[("1", "Первый")],
        apply=lambda q, v, r: q,
    )
    assert checkbox.multiple is True
    assert radio.multiple is False


def test_url_key_and_offcanvas_flags():
    regular = Filter(name="status", label="S", type="radio", choices=[], apply=lambda q, v, r: q)
    search = Filter(
        name="q", label="Поиск", type="search", url_param="q", apply=lambda q, v, r: q
    )
    assert regular.url_key == "f_status"
    assert regular.is_in_offcanvas is True
    assert regular.is_in_active is True
    assert search.url_key == "q"
    assert search.is_in_offcanvas is False
    assert search.is_in_active is False


def test_resolve_filters_values_and_drops_invalid():
    config = FiltersConfig(
        filters=[
            Filter(
                name="status",
                label="Статус",
                type="checkbox",
                choices=[("new", "Новый"), ("done", "Готов")],
                apply=lambda q, v, r: q,
            )
        ]
    )
    resolved = config.resolve({"f_status": ["new", "unknown"]})

    assert isinstance(resolved, ResolvedFilters)
    assert resolved.selected["status"] == ["new"]
    assert [c.selected for c in resolved.get_choices("status")] == [True, False]


def test_resolve_search_keeps_any_value():
    config = FiltersConfig(
        filters=[Filter(name="q", label="Поиск", type="search", url_param="q", apply=lambda q, v, r: q)]
    )
    resolved = config.resolve({"q": ["что угодно"]})
    assert resolved.selected["q"] == ["что угодно"]
    assert resolved.context()["filters"] == []


def test_cascade_hint_and_descendants_order():
    def child_choices(request, selected):
        if not selected.get("parent"):
            return []
        return [FilterChoice("c1", "Дочерний")]

    config = FiltersConfig(
        filters=[
            Filter(
                name="child",
                label="Ребёнок",
                type="select",
                depends_on=["parent"],
                empty_parent_behavior="hint",
                choices_provider=child_choices,
                apply=lambda q, v, r: q,
            ),
            Filter(
                name="parent",
                label="Родитель",
                type="select",
                choices=[("p1", "Родитель 1")],
                apply=lambda q, v, r: q,
            ),
        ]
    )

    resolved = config.resolve({"f_child": ["c1"]})
    assert resolved.selected["child"] == []
    assert "parent" in resolved.hints["child"]
    assert config.topological_order() == ["parent", "child"]
    assert config.descendants("parent") == ["child"]


def test_active_badges_use_labels():
    config = FiltersConfig(
        filters=[
            Filter(
                name="status",
                label="Статус",
                type="checkbox",
                choices=[("new", "Новый")],
                apply=lambda q, v, r: q,
            )
        ]
    )
    badges = config.resolve({"f_status": ["new"]}).active_badges()
    assert badges == [{"name": "status", "label": "Статус", "values": ["Новый"]}]


def test_apply_calls_filters_in_declaration_order():
    calls = []

    def apply_a(qs, values, request):
        calls.append(("a", list(values)))
        return qs

    def apply_b(qs, values, request):
        calls.append(("b", list(values)))
        return qs

    config = FiltersConfig(
        filters=[
            Filter(name="a", label="A", type="checkbox", choices=[("1", "1")], apply=apply_a),
            Filter(name="b", label="B", type="checkbox", choices=[("2", "2")], apply=apply_b),
        ]
    )
    resolved = config.resolve({"f_a": ["1"], "f_b": ["2"]})
    assert resolved.apply(object()) is not None
    assert calls == [("a", ["1"]), ("b", ["2"])]


def test_checkbox_template_marks_selected():
    config = FiltersConfig(
        filters=[
            Filter(
                name="status",
                label="Статус",
                type="checkbox",
                choices=[("new", "Новый"), ("done", "Готов")],
                apply=lambda q, v, r: q,
            )
        ]
    )
    resolved = config.resolve({"f_status": ["new"]})
    filter_obj = resolved.context()["filters"][0]

    html = render_to_string(
        "filters/blocks/types/checkbox.html",
        {"filter": filter_obj, "selected": resolved.selected},
    )
    assert 'type="checkbox"' in html
    assert 'value="new"' in html
    assert "checked" in html
    assert 'value="done"' in html


def test_container_renders_groups_and_results_target():
    config = FiltersConfig(
        filters=[
            Filter(
                name="status",
                label="Статус",
                type="radio",
                choices=[("new", "Новый")],
                apply=lambda q, v, r: q,
            )
        ]
    )
    resolved = config.resolve({})
    context = resolved.context() | {
        "results_target": "#results",
        "page_url": "/items/",
        "filters_indicator": "#loader",
        "filters_include": "input[name=q]",
    }
    html = render_to_string("filters/components/container.html", context)

    assert 'id="filters-form"' in html
    assert 'hx-target="#results"' in html
    assert 'hx-indicator="#loader"' in html
    assert 'hx-include="input[name=q]"' in html
    assert "Статус" in html
    assert "Применить" in html


def test_filter_mixin_dispatches_partial_render():
    class DemoView(FilterMixin):
        filter_config = FiltersConfig(
            filters=[
                Filter(
                    name="status",
                    label="Статус",
                    type="radio",
                    choices=[("new", "Новый")],
                    apply=lambda q, v, r: q,
                )
            ]
        )

    view = DemoView()
    request = RequestFactory().get("/items/", {"render": "filters"})
    view.request = request

    response = view.handle_filters(request)
    assert response.template_name == "filters/components/container.html"
    assert response.context_data["results_target"] == "#list-container"

    bad = RequestFactory().get("/items/", {"render": "filters", "changed": "missing"})
    view.request = bad
    assert view.handle_filters(bad).status_code == 400

    changed = RequestFactory().get(
        "/items/", {"render": "filters", "changed": "status"}
    )
    view.request = changed
    response = view.handle_filters(changed)
    assert response.template_name == "filters/components/changed-oob.html"
    assert response["HX-Reswap"] == "none"
