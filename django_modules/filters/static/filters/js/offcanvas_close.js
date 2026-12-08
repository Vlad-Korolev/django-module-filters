// django_modules/filters/static/filters/js/offcanvas_close.js
/**
 * Закрывает offcanvas #filters-offcanvas после успешного submit формы фильтров.
 *
 * HTMX 1.9.10: afterRequest.elt может быть НЕ формой (зависит от hx-target),
 * поэтому запоминаем форму при beforeRequest и закрываем offcanvas при afterRequest.
 */

(function () {
    let pendingForm = null;

    document.body.addEventListener('htmx:beforeRequest', function (event) {
        const elt = event.detail.elt;
        const form = elt && elt.closest ? elt.closest('#filters-form') : null;
        pendingForm = form || null;
    });

    document.body.addEventListener('htmx:afterRequest', function (event) {
        if (!event.detail.successful) {
            pendingForm = null;
            return;
        }
        if (!pendingForm) return;

        const offcanvasEl = document.getElementById('filters-offcanvas');
        pendingForm = null;
        if (!offcanvasEl || !window.bootstrap) return;

        window.bootstrap.Offcanvas.getOrCreateInstance(offcanvasEl).hide();
    });
})();