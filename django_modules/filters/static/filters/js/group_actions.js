// django_modules/filters/static/filters/js/group_actions.js
/**
 * Кнопки "Выбрать всё / Сбросить" в заголовке группы.
 * data-group="<name>" на кнопках.
 */

(function () {
    function group(name) {
        return document.getElementById('filter-group-' + name);
    }

    function groupInputs(name) {
        const container = group(name);
        if (!container) return [];
        return Array.from(container.querySelectorAll('input[type="checkbox"], input[type="radio"]'));
    }

    function resetSelects(name) {
        const container = group(name);
        if (!container) return;

        container.querySelectorAll('select[data-select]').forEach(function (el) {
            if (el.tomselect) {
                el.tomselect.clear();
            }
            el.value = '';
            el.dispatchEvent(new Event('change', { bubbles: true }));
        });
    }

    document.body.addEventListener('click', function (e) {
        const selectAll = e.target.closest('.select-all[data-group]');
        if (selectAll) {
            e.preventDefault();
            groupInputs(selectAll.dataset.group)
                .filter(function (el) { return el.value !== ''; })
                .forEach(function (el) { el.checked = true; });
            return;
        }

        const resetGroup = e.target.closest('.reset-group[data-group]');
        if (resetGroup) {
            e.preventDefault();
            groupInputs(resetGroup.dataset.group).forEach(function (el) { el.checked = false; });
            resetSelects(resetGroup.dataset.group);
        }
    });
})();