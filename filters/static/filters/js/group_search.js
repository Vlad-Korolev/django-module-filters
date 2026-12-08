// django_modules/filters/static/filters/js/group_search.js
/**
 * Поиск внутри группы фильтра (клиентская фильтрация choices).
 * input[data-search-inblock-input][data-filter-group="<name>"]
 * фильтрует .filter-item[data-search] внутри группы.
 */

(function () {
    function filterGroup(input) {
        const groupName = input.dataset.filterGroup;
        const query = input.value.toLowerCase().trim();
        if (!groupName) return;

        const group = document.getElementById('filter-group-' + groupName);
        if (!group) return;

        group.querySelectorAll('.filter-item[data-search]').forEach(function (item) {
            const haystack = (item.dataset.search || '').toLowerCase();
            item.style.display = (query === '' || haystack.includes(query)) ? '' : 'none';
        });
    }

    function bind() {
        document.querySelectorAll('[data-search-inblock-input][data-filter-group]').forEach(function (input) {
            if (input.dataset.searchBound === '1') return;
            input.dataset.searchBound = '1';
            input.addEventListener('input', function () { filterGroup(input); });
        });
    }

    bind();

    document.body.addEventListener('htmx:afterSettle', bind);
})();