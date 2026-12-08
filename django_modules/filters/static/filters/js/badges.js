// django_modules/filters/static/filters/js/badges.js
/**
 * Скролл-бейджи групп внутри offcanvas.
 * Строятся из [data-group-name], отображаются только если есть скролл.
 * Перестраиваются после HTMX-обновлений #filters-content.
 */

(function () {
    const offcanvasEl = document.getElementById('filters-offcanvas');
    const container = document.getElementById('filters-badges-container');
    if (!offcanvasEl || !container) return;

    function hasScroll() {
        const body = offcanvasEl.querySelector('.offcanvas-body');
        return body ? body.scrollHeight > body.clientHeight : false;
    }

    function buildBadges() {
        container.innerHTML = '';

        if (!hasScroll()) {
            container.style.display = 'none';
            return;
        }

        const groups = document.querySelectorAll('#filters-content [data-group-name]');
        const buttons = [];

        groups.forEach(function (el) {
            const name = el.dataset.groupName;
            if (!name) return;

            if (!el.id) {
                const groupName = el.querySelector('[data-group]')?.dataset.group;
                if (groupName) el.id = 'filter-group-' + groupName;
            }

            const badge = document.createElement('button');
            badge.type = 'button';
            badge.className = 'btn btn-dark btn-sm w-100';
            badge.style.cssText = 'cursor: pointer; font-size: 0.7rem; padding: 5px 10px; white-space: nowrap; text-align: right;';
            badge.textContent = name;

            badge.addEventListener('click', function () {
                const body = offcanvasEl.querySelector('.offcanvas-body');
                if (!el.id || !body) return;
                const target = document.getElementById(el.id);
                if (!target) return;

                const offset = target.getBoundingClientRect().top
                    - body.getBoundingClientRect().top
                    + body.scrollTop;

                body.scrollTo({ top: Math.max(0, offset - 10), behavior: 'smooth' });
            });

            container.appendChild(badge);
            buttons.push(badge);
        });

        if (buttons.length > 0) {
            let maxWidth = 0;
            buttons.forEach(function (b) { maxWidth = Math.max(maxWidth, b.offsetWidth); });
            buttons.forEach(function (b) { b.style.width = maxWidth + 'px'; });
        }

        container.style.display = 'flex';
    }

    buildBadges();

    document.body.addEventListener('htmx:afterSettle', function (e) {
        if (e.detail.target && e.detail.target.id === 'filters-content') {
            buildBadges();
        }
    });

    offcanvasEl.addEventListener('show.bs.offcanvas', function () {
        setTimeout(buildBadges, 360);
    });

    offcanvasEl.addEventListener('hide.bs.offcanvas', function () {
        container.style.display = 'none';
    });
})();