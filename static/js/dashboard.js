document.addEventListener('DOMContentLoaded', function () {
    var tooltipTriggers = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    tooltipTriggers.forEach(function (el) {
        new bootstrap.Tooltip(el);
    });

    var toasts = document.querySelectorAll('.toast');
    toasts.forEach(function (el) {
        new bootstrap.Toast(el).show();
    });

    var modalEl = document.getElementById('dashboardModal');
    var frame = document.getElementById('dashboardModalFrame');
    if (modalEl && frame) {
        var modal = new bootstrap.Modal(modalEl);

        document.querySelectorAll('[data-modal-url]').forEach(function (trigger) {
            trigger.addEventListener('click', function (event) {
                event.preventDefault();
                frame.src = trigger.getAttribute('data-modal-url');
                modal.show();
            });
        });

        window.addEventListener('message', function (event) {
            if (event.origin !== window.location.origin) {
                return;
            }
            if (event.data === 'dashboard:formSuccess') {
                modal.hide();
                window.location.reload();
            }
        });
    }
});
