(function () {
    const modalEl = document.getElementById('deleteConfirmModal');
    if (!modalEl) return;

    const modal = new bootstrap.Modal(modalEl);
    const titleEl = document.getElementById('deleteTargetTitle');
    const confirmButton = document.getElementById('confirmDeleteButton');
    let activeForm = null;

    document.addEventListener('click', function (event) {
        const trigger = event.target.closest('.js-delete-trigger');
        if (trigger) {
            activeForm = trigger.closest('.js-delete-form');
            if (!activeForm) return;
            if (titleEl) titleEl.textContent = activeForm.dataset.title || 'this item';
            modal.show();
            return;
        }

        const toastClose = event.target.closest('.cv-message__close');
        if (toastClose) {
            const toast = toastClose.closest('.cv-message');
            if (toast) {
                toast.classList.add('is-leaving');
                window.setTimeout(function () { toast.remove(); }, 220);
            }
        }
    });

    if (confirmButton) {
        confirmButton.addEventListener('click', function () {
            if (!activeForm) return;
            confirmButton.disabled = true;
            activeForm.submit();
        });
        modalEl.addEventListener('hidden.bs.modal', function () {
            confirmButton.disabled = false;
        });
    }

    document.querySelectorAll('.js-page-toast').forEach(function (toast, index) {
        window.setTimeout(function () {
            toast.classList.add('is-visible');
        }, index * 80 + 40);

        window.setTimeout(function () {
            toast.classList.add('is-leaving');
            window.setTimeout(function () { toast.remove(); }, 220);
        }, 2600 + index * 160);
    });
})();