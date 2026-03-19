(function () {
    const form = document.getElementById('uploadMediaForm');
    const input = document.getElementById('video');
    const trigger = document.getElementById('uploadMediaTrigger');
    const label = document.getElementById('uploadMediaLabel');
    const inlineToastStack = document.getElementById('uploadInlineToastStack');

    if (!input || !trigger || !label) return;

    function removeToast(toast) {
        if (!toast) return;
        toast.classList.add('is-leaving');
        window.setTimeout(function () {
            toast.remove();
        }, 220);
    }

    function showToast(message, type) {
        const stack = inlineToastStack || document.getElementById('pageToastStack');
        if (!stack) return;

        const toast = document.createElement('div');
        toast.className = 'cv-message cv-message--' + (type || 'error') + ' js-page-toast';
        toast.innerHTML = [
            '<div class="cv-message__icon"><i class="bi bi-x-circle-fill"></i></div>',
            '<div class="cv-message__content"></div>',
            '<button type="button" class="cv-message__close" aria-label="Close"><i class="bi bi-x"></i></button>'
        ].join('');
        toast.querySelector('.cv-message__content').textContent = message;
        stack.appendChild(toast);

        window.requestAnimationFrame(function () {
            toast.classList.add('is-visible');
        });

        window.setTimeout(function () {
            removeToast(toast);
        }, 3200);
    }

    function hydratePageToasts() {
        document.querySelectorAll('.js-page-toast').forEach(function (toast, index) {
            window.setTimeout(function () {
                toast.classList.add('is-visible');
            }, 30 + index * 60);

            window.setTimeout(function () {
                removeToast(toast);
            }, 3200 + index * 180);
        });
    }

    function getFilesSummary(files) {
        if (!files.length) {
            return 'No files selected';
        }

        if (files.length === 1) {
            return files[0].name;
        }

        const imageOnly = files.every(function (file) {
            return (file.type || '').startsWith('image/');
        });

        if (imageOnly) {
            return files.length + ' image files selected';
        }

        return files.length + ' files selected';
    }

    function validateSelection(files) {
        const videoFiles = files.filter(function (file) {
            return (file.type || '').startsWith('video/');
        });
        const imageFiles = files.filter(function (file) {
            return (file.type || '').startsWith('image/');
        });

        if (videoFiles.length > 1) {
            return 'Only one video can be uploaded in a single post.';
        }

        if (videoFiles.length > 0 && imageFiles.length > 0) {
            return 'Please upload either one video or one or more images in the same post.';
        }

        return '';
    }

    trigger.addEventListener('click', function () {
        input.click();
    });

    input.addEventListener('change', function () {
        const files = Array.from(input.files || []);
        label.textContent = getFilesSummary(files);

        const error = validateSelection(files);
        if (error) {
            showToast(error, 'error');
        }
    });

    if (form) {
        form.addEventListener('submit', function (event) {
            const files = Array.from(input.files || []);
            const error = validateSelection(files);
            if (error) {
                event.preventDefault();
                showToast(error, 'error');
            }
        });
    }

    document.addEventListener('click', function (event) {
        const closeButton = event.target.closest('.cv-message__close');
        if (!closeButton) return;
        removeToast(closeButton.closest('.cv-message'));
    });

    hydratePageToasts();
})();
