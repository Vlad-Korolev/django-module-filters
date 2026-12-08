// django_modules/filters/static/filters/js/group_nav.js
/**
 * Навигация по клику на бейдж активного фильтра:
 * - открыть offcanvas #filters-offcanvas;
 * - после анимации — скролл к группе #filter-group-<name>.
 *
 * Если группы нет в DOM (offcanvas ещё грузится) — просто открыть.
 */

(function () {
    const offcanvasEl = document.getElementById('filters-offcanvas');
    if (!offcanvasEl) return;

    function scrollToGroup(name) {
        const target = document.getElementById('filter-group-' + name);
        const body = offcanvasEl.querySelector('.offcanvas-body');
        if (!target || !body) return;

        const offset = target.getBoundingClientRect().top
            - body.getBoundingClientRect().top
            + body.scrollTop;

        body.scrollTo({ top: Math.max(0, offset - 10), behavior: 'smooth' });
    }

    function openAndScroll(name) {
        const target = document.getElementById('filter-group-' + name);

        if (target) {
            // Группа уже в DOM — открываем и скроллим после анимации.
            const onShown = function () {
                offcanvasEl.removeEventListener('shown.bs.offcanvas', onShown);
                scrollToGroup(name);
            };
            offcanvasEl.addEventListener('shown.bs.offcanvas', onShown);
        }
        // Если группы нет — просто открываем.

        const offcanvas = bootstrap.Offcanvas.getOrCreateInstance(offcanvasEl);
        offcanvas.show();
    }

    // Делегирование: клик по бейджу в #active-filters.
    document.body.addEventListener('click', function (e) {
        const btn = e.target.closest('#active-filters button[data-filter-group]');
        if (!btn) return;
        e.preventDefault();
        openAndScroll(btn.dataset.filterGroup);
    });
})();