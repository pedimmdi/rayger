document.addEventListener('DOMContentLoaded', function() {
    console.log('%cPoll Detail Page - Rayger Loaded', 'color: #60a5fa; font-weight: bold');

    const optionLabels = document.querySelectorAll('.option-label');

    optionLabels.forEach(function(label) {
        const input = label.querySelector('input[type="radio"]');
        input.addEventListener('change', function() {
            optionLabels.forEach(function(l) {
                l.classList.remove('selected');
            });
            label.classList.add('selected');
        });
    });
});