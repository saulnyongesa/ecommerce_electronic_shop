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
            } else if (event.data && event.data.type === 'category-created') {
                // Unlike the generic success path above, this does NOT
                // reload the page -- it's triggered from inside the
                // product form's "+ New category" modal, and reloading
                // would silently discard whatever the user had already
                // typed into the rest of the form.
                modal.hide();
                var select = document.getElementById('id_category');
                if (select) {
                    var option = document.createElement('option');
                    option.value = event.data.id;
                    option.textContent = event.data.name;
                    option.selected = true;
                    select.appendChild(option);
                }
            }
        });
    }

    var deleteModalEl = document.getElementById('confirmDeleteModal');
    if (deleteModalEl) {
        var deleteModal = new bootstrap.Modal(deleteModalEl);
        var deleteForm = document.getElementById('confirmDeleteForm');
        var deleteNameEl = document.getElementById('confirmDeleteName');
        var deleteVerbEl = document.getElementById('confirmDeleteVerb');
        var deleteNoteEl = document.getElementById('confirmDeleteNote');
        var deleteSubmitEl = document.getElementById('confirmDeleteSubmit');

        document.querySelectorAll('[data-confirm-delete-url]').forEach(function (trigger) {
            trigger.addEventListener('click', function (event) {
                event.preventDefault();
                var verb = trigger.getAttribute('data-confirm-delete-verb') || 'Delete';
                deleteForm.action = trigger.getAttribute('data-confirm-delete-url');
                deleteNameEl.textContent = trigger.getAttribute('data-confirm-delete-name') || 'this item';
                deleteVerbEl.textContent = verb;
                deleteNoteEl.textContent = trigger.getAttribute('data-confirm-delete-note') || 'This cannot be undone.';
                deleteSubmitEl.textContent = verb;
                deleteModal.show();
            });
        });
    }

    document.querySelectorAll('.gallery-slot input[type="file"]').forEach(function (input) {
        input.addEventListener('change', function () {
            var preview = input.closest('.gallery-slot').querySelector('.gallery-preview');
            if (input.files && input.files[0]) {
                var reader = new FileReader();
                reader.onload = function (event) {
                    preview.src = event.target.result;
                    preview.style.display = 'block';
                };
                reader.readAsDataURL(input.files[0]);
            }
        });
    });

    var liveStatsIndicator = document.getElementById('liveStatsIndicator');
    if (liveStatsIndicator) {
        var liveStatsUrl = liveStatsIndicator.getAttribute('data-live-stats-url');
        var updatedAtEl = document.getElementById('liveStatsUpdatedAt');

        var poll = function () {
            fetch(liveStatsUrl, { headers: { 'X-Requested-With': 'XMLHttpRequest' } })
                .then(function (response) { return response.json(); })
                .then(function (data) {
                    Object.keys(data).forEach(function (key) {
                        var el = document.querySelector('[data-stat="' + key + '"]');
                        if (el) {
                            el.textContent = data[key];
                        }
                    });
                    if (updatedAtEl && data.updated_at) {
                        var updated = new Date(data.updated_at);
                        var secondsAgo = Math.max(0, Math.round((Date.now() - updated.getTime()) / 1000));
                        updatedAtEl.textContent = secondsAgo <= 1 ? 'just now' : secondsAgo + 's ago';
                    }
                })
                .catch(function () {
                    // A missed poll is not worth surfacing to the user --
                    // the next interval just tries again.
                });
        };

        poll();
        setInterval(poll, 5000);
    }
});
