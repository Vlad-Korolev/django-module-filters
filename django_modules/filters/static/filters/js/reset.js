// django_modules/filters/static/filters/js/reset.js
// Сброс фильтров: снимает выбор и отправляет форму заново.

(function () {
    'use strict';

    document.addEventListener('click', function (event) {
        var button = event.target.closest('[data-filters-reset]');
        if (!button) {
            return;
        }

        var form = document.getElementById('filters-form');
        if (!form) {
            return;
        }

        form.querySelectorAll('input[type=checkbox], input[type=radio]').forEach(function (element) {
            element.checked = false;
        });
        form.querySelectorAll('select').forEach(function (element) {
            element.selectedIndex = 0;
        });
        form.requestSubmit();
    });
})();
