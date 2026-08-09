// Electronic Shop scripts

document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach(function (el) {
        new bootstrap.Tooltip(el);
    });

    var countdown = document.querySelector('[data-countdown-until]');
    if (countdown) {
        var deadline = new Date(countdown.getAttribute('data-countdown-until')).getTime();

        var tick = function () {
            var remaining = deadline - Date.now();
            if (remaining <= 0) {
                countdown.textContent = 'Offer ended';
                return;
            }
            var days = Math.floor(remaining / (1000 * 60 * 60 * 24));
            var hours = Math.floor((remaining / (1000 * 60 * 60)) % 24);
            var minutes = Math.floor((remaining / (1000 * 60)) % 60);
            var seconds = Math.floor((remaining / 1000) % 60);

            var setSegment = function (name, value) {
                var el = countdown.querySelector('[data-segment="' + name + '"]');
                if (el) {
                    el.textContent = String(value).padStart(2, '0');
                }
            };
            setSegment('days', days);
            setSegment('hours', hours);
            setSegment('minutes', minutes);
            setSegment('seconds', seconds);
        };

        tick();
        setInterval(tick, 1000);
    }

    var mainImage = document.getElementById('productMainImage');
    if (mainImage) {
        document.querySelectorAll('.product-gallery-thumb').forEach(function (thumb) {
            thumb.addEventListener('click', function () {
                mainImage.src = thumb.getAttribute('data-full');
            });
        });
    }
});
