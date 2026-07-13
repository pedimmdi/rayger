document.addEventListener('DOMContentLoaded', function() {
    console.log('%cPoll Create Page - Rayger Loaded', 'color: #60a5fa; font-weight: bold');

    const addBtn = document.getElementById('add-option-btn');
    const hiddenOptions = document.querySelectorAll('.option-input.hidden');
    let nextIndex = 0;

    function updateButtonState() {
        const remaining = document.querySelectorAll('.option-input.hidden').length;
        if (remaining === 0) {
            addBtn.disabled = true;
            addBtn.innerHTML = '<i class="fas fa-check"></i> Max options reached';
        }
    }

    addBtn.addEventListener('click', function() {
        const next = document.querySelector('.option-input.hidden');
        if (next) {
            next.classList.remove('hidden');
            next.querySelector('input').focus();
        }
        updateButtonState();
    });

    updateButtonState();
});