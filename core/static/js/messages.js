document.addEventListener('DOMContentLoaded', function () {
    const alerts = document.querySelectorAll('.alert');

    alerts.forEach(function (alert) {
        // دکمه بستن
        const closeBtn = document.createElement('button');
        closeBtn.className = 'alert-close';
        closeBtn.innerHTML = '&times;';
        closeBtn.setAttribute('aria-label', 'Close');
        closeBtn.addEventListener('click', function () {
            dismissAlert(alert);
        });
        alert.appendChild(closeBtn);

        // حذف خودکار بعد از ۵ ثانیه
        setTimeout(function () {
            dismissAlert(alert);
        }, 5000);
    });

    function dismissAlert(alert) {
        alert.style.animation = 'fadeOut 0.3s ease-out forwards';
        setTimeout(function () {
            alert.remove();
        }, 300);
    }
});